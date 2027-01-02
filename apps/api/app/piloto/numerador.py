"""Medição do numerador do piloto territorial, issue #15.

Liga o módulo puro de cobertura (``app.piloto.cobertura``) aos artefatos
reais que já existem no repositório, sem rede, sem banco, sem rota e
sem migration:

- cadastro: o artefato normalizado da ingestão do IBGE
  (``normalizado.json``, formato de
  ``app.ingestion.ibge_localidades.to_dataset``, o mesmo que a API de
  entes da #11 consome), contando quantos dos municípios do recorte
  ``350040`` estão presentes com nome e hierarquia conferidos;
- fontes: o catálogo da #12 (``app.catalog.CATALOG``), contando quais
  fontes aplicáveis estão aprovadas para ingestão inicial, sem
  inventar aprovação, conjunto inventariado ou pendente é faltante
  nomeado, nunca aprovado por inferência;
- ingestão: o resumo de execução do pipeline da #13
  (``execucao.json``, ``PipelineResult.summary``), registrando se há
  coleta íntegra ou falha nomeada.

Honestidade como gate, igual ao resto do projeto:

- sem artefato de cadastro ou sem resumo de execução, o numerador
  daquele tipo é ``unknown`` nomeado, nunca zero nem estimado;
- artefato presente mas fora da forma conhecida, sem proveniência da
  fonte oficial, com validação reprovada ou com defeito de qualidade
  num município do recorte não vira número bonito: forma inválida é
  recusada com erro nomeado e município com nome ou pai divergente
  não conta como presente, fica nomeado em ``defeitos`` e como
  faltante no indicador;
- cobertura parcial nunca é vendida como completa e duplicado não
  mascara ausência, regras herdadas de ``calcular_cobertura``;
- o indicador de ingestão segue ``unknown`` mesmo com coleta íntegra
  registrada, porque o denominador é coletas esperadas na cadência
  registrada e a fonte aprovada não declara calendário fixo, além de
  agendamento real e banco provisionado seguirem pendentes na #13.
  Coleta íntegra é evidência nomeada, não percentual inventado;
- proveniência é vinculada, não só conferida por forma: as URLs da
  coleta são exatamente os dois endpoints oficiais do loader da #11,
  cada hash está amarrado à sua URL, a data de coleta é instante
  parseável com fuso, relatório de qualidade presente precisa estar
  aprovado e coerente com a coleta, resumo de execução íntegro só
  aceita os artefatos oficiais com ``publishable`` falso, e catálogo
  passado por parâmetro traz exatamente os slugs registrados, sem
  remover nem acrescentar entrada, não promove fonte a aprovada nem
  muda o tipo de entrada registrada, aprovação é mudança editorial
  revisada no catálogo da #12, nunca inferência de quem chama a
  medição. Remover fonte não aprovada encolheria o denominador e
  venderia cobertura parcial como completa, então subconjunto é
  recusado, não conservador; só rebaixamento de status segue aceito.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.catalog import CATALOG, validate_catalog
from app.catalog.models import CatalogEntry
from app.ingestion.ibge_localidades import MUNICIPALITIES_URL, STATES_URL
from app.piloto.cobertura import (
    RECORTE_PILOTO,
    IndicadorCobertura,
    RecortePiloto,
    ResumoPiloto,
    calcular_cobertura,
    resumir_piloto,
)

STATUS_APROVADA = "approved_initial_ingestion"
FONTE_CADASTRO_NOME = "IBGE, API de Localidades"
FONTE_CADASTRO_SLUG = "ibge-localidades"
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
# Endpoints oficiais da coleta do cadastro, os mesmos do loader da #11
# e do pipeline da #13. Proveniência com URL fora deste conjunto, ou
# faltando um deles, não é a coleta registrada da fonte aprovada.
URLS_OFICIAIS_CADASTRO = (STATES_URL, MUNICIPALITIES_URL)
_ETAPAS_PIPELINE = frozenset(
    {"catalog_gate", "collection", "validation", "load_plan"}
)


@dataclass(frozen=True)
class MedicaoCadastro:
    indicador: IndicadorCobertura
    presentes: tuple[str, ...]
    defeitos: tuple[str, ...]
    evidencias: tuple[str, ...]
    desconhecido_motivo: str | None


@dataclass(frozen=True)
class MedicaoFontes:
    indicador: IndicadorCobertura
    aplicaveis: tuple[str, ...]
    aprovadas: tuple[str, ...]
    nao_aprovadas: tuple[str, ...]
    evidencias: tuple[str, ...]
    desconhecido_motivo: str | None


@dataclass(frozen=True)
class MedicaoIngestao:
    indicador: IndicadorCobertura
    estado: str
    evidencias: tuple[str, ...]
    desconhecido_motivo: str


@dataclass(frozen=True)
class MedicaoPiloto:
    cadastro: MedicaoCadastro
    fontes: MedicaoFontes
    ingestao: MedicaoIngestao
    resumo: ResumoPiloto


def _recusar(mensagem: str) -> ValueError:
    return ValueError(f"medição do numerador recusada: {mensagem}")


def _validar_instante(valor: Any, contexto: str) -> str:
    """Exige instante ISO 8601 parseável e com fuso, como o pipeline grava."""
    if not isinstance(valor, str) or not valor.strip():
        raise _recusar(f"{contexto} sem data de coleta registrada")
    try:
        instante = datetime.fromisoformat(valor.replace("Z", "+00:00"))
    except ValueError:
        raise _recusar(
            f"{contexto} com data de coleta fora do formato ISO 8601"
        ) from None
    if instante.tzinfo is None:
        raise _recusar(f"{contexto} com data de coleta sem fuso horário")
    return valor


def _validar_hashes_vinculados(
    hashes: Any, contexto: str
) -> dict[str, str]:
    """Hashes amarrados exatamente às URLs oficiais da coleta."""
    if (
        not isinstance(hashes, dict)
        or set(hashes) != set(URLS_OFICIAIS_CADASTRO)
        or not all(
            isinstance(valor, str) and _SHA256_RE.match(valor)
            for valor in hashes.values()
        )
    ):
        raise _recusar(
            f"{contexto} sem sha256 vinculado a cada URL oficial da coleta"
        )
    return hashes


def _validar_artefatos_brutos(artefatos: Any, contexto: str) -> dict[str, str]:
    """Artefatos brutos exatamente dos endpoints oficiais, um por URL."""
    if not isinstance(artefatos, list) or not artefatos:
        raise _recusar(f"{contexto} sem artefatos brutos da coleta")
    hashes: dict[str, str] = {}
    for item in artefatos:
        if not isinstance(item, dict):
            raise _recusar(f"{contexto} com artefato bruto fora da forma")
        url = item.get("url")
        sha256 = item.get("sha256")
        if (
            not isinstance(url, str)
            or url in hashes
            or not isinstance(sha256, str)
            or not _SHA256_RE.match(sha256)
        ):
            raise _recusar(
                f"{contexto} com artefato bruto sem URL oficial e sha256"
            )
        algoritmo = item.get("hash_algorithm")
        if algoritmo is not None and algoritmo != "sha256":
            raise _recusar(f"{contexto} com algoritmo de hash divergente")
        tamanho = item.get("byte_size")
        if tamanho is not None and (
            not isinstance(tamanho, int)
            or isinstance(tamanho, bool)
            or tamanho <= 0
        ):
            raise _recusar(f"{contexto} com tamanho de artefato inválido")
        hashes[url] = sha256
    if set(hashes) != set(URLS_OFICIAIS_CADASTRO):
        raise _recusar(
            f"{contexto} com artefatos fora dos endpoints oficiais da "
            "coleta do cadastro"
        )
    return hashes


def _validar_relatorio_qualidade(
    relatorio: Any,
    *,
    coletado_em: str,
    hashes_esperados: Mapping[str, str],
    contexto: str,
) -> None:
    """Relatório de qualidade presente precisa aprovar esta coleta.

    ``ok`` reprovado ou erro nomeado recusa a medição mesmo com a
    validação aprovada, e os campos de vínculo que o pipeline grava,
    quando presentes, têm de apontar para a mesma fonte, o mesmo
    instante e os mesmos hashes da coleta medida.
    """
    if (
        not isinstance(relatorio, dict)
        or relatorio.get("ok") is not True
        or relatorio.get("errors") != []
    ):
        raise _recusar(f"{contexto} com relatório de qualidade reprovado")
    if relatorio.get("source_slug", FONTE_CADASTRO_SLUG) != FONTE_CADASTRO_SLUG:
        raise _recusar(f"{contexto} com qualidade de outra fonte")
    if relatorio.get("source_status", STATUS_APROVADA) != STATUS_APROVADA:
        raise _recusar(f"{contexto} com qualidade de fonte não aprovada")
    if relatorio.get("collected_at", coletado_em) != coletado_em:
        raise _recusar(f"{contexto} com qualidade de outra coleta")
    if "artifacts" in relatorio:
        hashes = _validar_artefatos_brutos(relatorio["artifacts"], contexto)
        if hashes != dict(hashes_esperados):
            raise _recusar(
                f"{contexto} com hashes da qualidade divergentes da coleta"
            )


def _validar_catalogo_confiavel(
    catalogo: tuple[CatalogEntry, ...],
) -> None:
    """Catálogo por parâmetro não inventa aprovação nem muda o conjunto.

    O conjunto de slugs recebido tem de ser exatamente o do catálogo
    registrado da #12, sem remoção nem adição: remover fonte não
    aprovada, o portal ou qualquer entrada encolhe o denominador e
    pode vender cobertura parcial como completa, e acrescentar slug
    inventa denominador fora do registro. Catálogo vazio é remoção
    de tudo e também é recusado, sem atalho para ``unknown``.
    Promover fonte a ``approved_initial_ingestion`` fora do registro,
    aprovar slug desconhecido ou trocar o ``kind`` de entrada
    registrada segue recusado. Só rebaixamento conservador de status
    de fonte já aprovada, e cadência declarada, seguem aceitos.
    Aprovação ou entrada nova de verdade entra como mudança editorial
    revisada no catálogo, e aí o registrado e o recebido concordam.
    """
    registrado = {entrada.slug: entrada for entrada in CATALOG}
    recebidos = {entrada.slug for entrada in catalogo}
    if recebidos != set(registrado):
        faltando = sorted(set(registrado) - recebidos)
        sobrando = sorted(recebidos - set(registrado))
        raise _recusar(
            "catálogo divergente do registrado, faltando "
            f"{faltando or 'nenhuma'} e sobrando {sobrando or 'nenhuma'}, "
            "denominador não muda por parâmetro"
        )
    validate_catalog(catalogo)
    for entrada in catalogo:
        oficial = registrado.get(entrada.slug)
        if entrada.status == STATUS_APROVADA and (
            oficial is None or oficial.status != STATUS_APROVADA
        ):
            raise _recusar(
                f"fonte {entrada.slug} aprovada fora do catálogo "
                "registrado, aprovação não nasce de parâmetro"
            )
        if oficial is not None and entrada.kind != oficial.kind:
            raise _recusar(
                f"fonte {entrada.slug} com tipo divergente do catálogo "
                "registrado, denominador não muda por parâmetro"
            )


def _validar_proveniencia_cadastro(proveniencia: Any) -> dict[str, Any]:
    if not isinstance(proveniencia, dict):
        raise _recusar("artefato de cadastro sem proveniência registrada")
    if proveniencia.get("source_name") != FONTE_CADASTRO_NOME:
        raise _recusar("proveniência fora da fonte oficial do IBGE Localidades")
    urls = proveniencia.get("source_urls")
    if (
        not isinstance(urls, list)
        or len(urls) != len(URLS_OFICIAIS_CADASTRO)
        or set(urls) != set(URLS_OFICIAIS_CADASTRO)
    ):
        raise _recusar(
            "proveniência sem exatamente as URLs oficiais da coleta do "
            "cadastro"
        )
    _validar_instante(proveniencia.get("collected_at"), "proveniência")
    _validar_hashes_vinculados(
        proveniencia.get("content_sha256"), "proveniência"
    )
    return proveniencia


def medir_cadastro(
    artefato: Mapping[str, Any] | None = None,
    recorte: RecortePiloto = RECORTE_PILOTO,
) -> MedicaoCadastro:
    """Mede quantos municípios do recorte estão no cadastro de entes.

    ``artefato=None`` é a ausência real de artefato provisionado ou
    fornecido e gera ``unknown`` nomeado. Com artefato, só conta como
    presente o município do recorte com tipo ``municipality``, nome
    oficial igual ao do recorte conferido na fonte e pai sendo a UF
    do prefixo do código. Município nacional fora do recorte não é
    inesperado, ele está fora do escopo da medição, não é defeito.
    Duplicado dentro do recorte é preservado para o indicador nomear.
    """
    esperado = recorte.codigos_esperados
    if artefato is None:
        motivo = (
            "nenhum artefato normalizado de cadastro fornecido ou "
            "provisionado para medir, numerador não estimado"
        )
        return MedicaoCadastro(
            indicador=calcular_cobertura("cadastro de entes", esperado, None),
            presentes=(),
            defeitos=(),
            evidencias=(motivo,),
            desconhecido_motivo=motivo,
        )
    if not isinstance(artefato, Mapping):
        raise _recusar("artefato de cadastro deve ser o objeto normalizado")
    for chave in ("provenance", "validation", "territorial_units"):
        if chave not in artefato:
            raise _recusar(f"artefato de cadastro sem a chave {chave}")
    catalogo = artefato.get("catalog")
    if catalogo is not None:
        registrada = next(
            e for e in CATALOG if e.slug == FONTE_CADASTRO_SLUG
        )
        vinculos = {
            "slug": registrada.slug,
            "status": registrada.status,
            "doc_ref": registrada.doc_ref,
            "official_url": registrada.official_url,
        }
        if not isinstance(catalogo, dict) or any(
            catalogo.get(chave, esperado) != esperado
            for chave, esperado in vinculos.items()
        ):
            raise _recusar(
                "artefato ligado a fonte divergente da IBGE Localidades "
                "registrada no catálogo"
            )
    proveniencia = _validar_proveniencia_cadastro(artefato.get("provenance"))
    if "quality_report" in artefato:
        _validar_relatorio_qualidade(
            artefato.get("quality_report"),
            coletado_em=proveniencia["collected_at"],
            hashes_esperados=proveniencia["content_sha256"],
            contexto="artefato de cadastro",
        )
    validacao = artefato.get("validation")
    if (
        not isinstance(validacao, dict)
        or validacao.get("ok") is not True
        or validacao.get("errors") != []
    ):
        raise _recusar("artefato sem validação de ingestão aprovada")
    unidades = artefato.get("territorial_units")
    if not isinstance(unidades, list) or not unidades:
        raise _recusar("artefato sem registros de entes")
    por_id: dict[str, dict[str, Any]] = {}
    for unidade in unidades:
        if not isinstance(unidade, dict) or not isinstance(
            unidade.get("id"), str
        ):
            raise _recusar("registro de ente fora da forma conhecida")
        por_id[unidade["id"]] = unidade

    nome_por_codigo = {m.codigo_ibge: m.nome for m in recorte.municipios}
    observados: list[str] = []
    defeitos: list[str] = []
    for unidade in unidades:
        codigo = unidade.get("ibge_code")
        if codigo not in nome_por_codigo:
            continue
        if unidade.get("type_code") != "municipality":
            defeitos.append(
                f"{codigo} presente com tipo {unidade.get('type_code')!r}, "
                "não conta como município do recorte"
            )
            continue
        if unidade.get("official_name") != nome_por_codigo[codigo]:
            defeitos.append(
                f"{codigo} com nome oficial "
                f"{unidade.get('official_name')!r} divergente do recorte "
                f"({nome_por_codigo[codigo]!r}), não conta como presente"
            )
            continue
        pai = por_id.get(unidade.get("parent_id") or "")
        if (
            pai is None
            or pai.get("type_code") != "state"
            or pai.get("ibge_code") != codigo[:2]
        ):
            defeitos.append(
                f"{codigo} sem hierarquia para a UF do prefixo do código, "
                "não conta como presente"
            )
            continue
        observados.append(codigo)

    indicador = calcular_cobertura("cadastro de entes", esperado, observados)
    municipios_no_artefato = sum(
        1 for u in unidades if u.get("type_code") == "municipality"
    )
    evidencias = [
        f"fonte {proveniencia['source_name']}, coleta registrada em "
        f"{proveniencia['collected_at']}",
        "URLs oficiais da coleta: " + ", ".join(proveniencia["source_urls"]),
        f"artefato com {len(unidades)} entes, {municipios_no_artefato} "
        "municípios em âmbito nacional, medição restrita aos "
        f"{len(esperado)} códigos do recorte {recorte.regiao_imediata_codigo}",
    ]
    excluidos = validacao.get("excluded")
    if isinstance(excluidos, list) and excluidos:
        nomes = ", ".join(
            f"{item.get('name')} ({item.get('ibge_code')})"
            for item in excluidos
            if isinstance(item, dict)
        )
        if nomes:
            evidencias.append(
                "exclusões nomeadas da coleta nacional, fora do recorte: "
                + nomes
            )
    return MedicaoCadastro(
        indicador=indicador,
        presentes=tuple(sorted(set(observados))),
        defeitos=tuple(defeitos),
        evidencias=tuple(evidencias),
        desconhecido_motivo=None,
    )


def medir_fontes(
    catalogo: tuple[CatalogEntry, ...] = CATALOG,
) -> MedicaoFontes:
    """Mede fontes aplicáveis aprovadas no catálogo da #12.

    Aplicável neste corte é toda entrada do catálogo que não é portal:
    o portal é fonte-mãe dos conjuntos, contá-lo dobraria o TSE no
    denominador. Nenhuma ficha declara aplicabilidade territorial ao
    recorte, então o denominador é o catálogo inteiro fora o portal,
    escolha conservadora que nunca vende o piloto como completo com
    fonte pendente ou inventariada escondida. Aprovada é só o status
    ``approved_initial_ingestion`` registrado, aprovação nunca é
    inferida de inventário, licença ou existência de URL.
    """
    _validar_catalogo_confiavel(catalogo)
    aplicaveis = tuple(e for e in catalogo if e.kind != "portal")
    if not aplicaveis:
        motivo = (
            "catálogo sem fonte aplicável registrada, denominador "
            "desconhecido e numerador não estimado"
        )
        return MedicaoFontes(
            indicador=calcular_cobertura("fontes", None, None),
            aplicaveis=(),
            aprovadas=(),
            nao_aprovadas=(),
            evidencias=(motivo,),
            desconhecido_motivo=motivo,
        )
    aprovadas = tuple(
        e.slug for e in aplicaveis if e.status == STATUS_APROVADA
    )
    nao_aprovadas = tuple(
        f"{e.slug} ({e.status})"
        for e in aplicaveis
        if e.status != STATUS_APROVADA
    )
    indicador = calcular_cobertura(
        "fontes",
        [e.slug for e in aplicaveis],
        list(aprovadas),
    )
    evidencias = (
        f"catálogo com {len(catalogo)} entradas, denominador de "
        f"{len(aplicaveis)} fontes aplicáveis fora o portal fonte-mãe",
        "aprovadas para ingestão inicial: "
        + (", ".join(aprovadas) if aprovadas else "nenhuma"),
        "não aprovadas, nomeadas e nunca promovidas por inferência: "
        + (", ".join(nao_aprovadas) if nao_aprovadas else "nenhuma"),
    )
    return MedicaoFontes(
        indicador=indicador,
        aplicaveis=tuple(e.slug for e in aplicaveis),
        aprovadas=aprovadas,
        nao_aprovadas=nao_aprovadas,
        evidencias=evidencias,
        desconhecido_motivo=None,
    )


def _motivo_unknown_ingestao(
    aprovadas: Mapping[str, CatalogEntry],
    *,
    agendamento_registrado: bool,
    banco_provisionado: bool,
) -> str:
    """Motivo do ``unknown`` derivado do estado declarado, sem texto velho.

    A cadência vem da ficha de cada fonte aprovada no catálogo e o
    agendamento e o banco são parâmetros explícitos de quem chama,
    com padrão pendente. Pendência resolvida sai do motivo, e mesmo
    sem pendência o indicador segue ``unknown`` até alguém fornecer
    as coletas esperadas no período, denominador nunca estimado.
    """
    pendencias: list[str] = []
    if not aprovadas:
        pendencias.append("nenhuma fonte aprovada registrada no catálogo")
    else:
        frequencias = "; ".join(
            f"{slug}: {entrada.update_frequency or 'sem frequência registrada'}"
            for slug, entrada in sorted(aprovadas.items())
        )
        sem_calendario = any(
            not entrada.update_frequency
            or "sem calendário fixo" in entrada.update_frequency.lower()
            for entrada in aprovadas.values()
        )
        if sem_calendario:
            pendencias.append(
                f"cadência registrada sem calendário fixo ({frequencias})"
            )
    if not agendamento_registrado:
        pendencias.append("agendamento real pendente na #13")
    if not banco_provisionado:
        pendencias.append("banco provisionado pendente na #13")
    if pendencias:
        return (
            "denominador de coletas esperadas desconhecido, "
            + ", ".join(pendencias)
            + ", percentual não estimado"
        )
    return (
        "denominador de coletas esperadas no período não fornecido à "
        "medição, percentual não estimado"
    )


def medir_ingestao(
    resumo_execucao: Mapping[str, Any] | None = None,
    catalogo: tuple[CatalogEntry, ...] = CATALOG,
    *,
    agendamento_registrado: bool = False,
    banco_provisionado: bool = False,
) -> MedicaoIngestao:
    """Registra o estado da ingestão sem inventar denominador.

    O denominador deste tipo é coletas esperadas na cadência
    registrada de cada fonte aprovada. A única fonte aprovada não
    declara calendário fixo no catálogo e agendamento real e banco
    provisionado seguem pendentes na #13, então o indicador é
    ``unknown`` nomeado em qualquer estado: sem execução registrada,
    com falha nomeada ou com coleta íntegra registrada. O motivo é
    derivado da cadência registrada e dos parâmetros explícitos de
    agendamento e banco, para não envelhecer em texto fixo quando a
    #13 avançar. Execução de fonte não aprovada, sucesso sem os
    artefatos oficiais vinculados, sem data de coleta, publicável ou
    sem relatório íntegro da mesma coleta é recusado com erro
    nomeado, nunca contado.
    """
    if not isinstance(agendamento_registrado, bool) or not isinstance(
        banco_provisionado, bool
    ):
        raise _recusar(
            "estado de agendamento e banco deve ser declarado em booleano"
        )
    _validar_catalogo_confiavel(catalogo)
    aprovadas = {
        e.slug: e
        for e in catalogo
        if e.kind != "portal" and e.status == STATUS_APROVADA
    }
    motivo = _motivo_unknown_ingestao(
        aprovadas,
        agendamento_registrado=agendamento_registrado,
        banco_provisionado=banco_provisionado,
    )
    indicador = calcular_cobertura("ingestão", None, None)
    if resumo_execucao is None:
        return MedicaoIngestao(
            indicador=indicador,
            estado="sem_execucao_registrada",
            evidencias=(
                "nenhum resumo de execução do pipeline fornecido ou "
                "provisionado para medir",
                motivo,
            ),
            desconhecido_motivo=motivo,
        )
    if not isinstance(resumo_execucao, Mapping):
        raise _recusar("resumo de execução deve ser o objeto do pipeline")
    status = resumo_execucao.get("status")
    slug = resumo_execucao.get("source_slug")
    etapa = resumo_execucao.get("stage")
    if (
        status not in ("succeeded", "failed")
        or not isinstance(slug, str)
        or etapa not in _ETAPAS_PIPELINE
    ):
        raise _recusar("resumo de execução fora da forma do pipeline")
    if slug not in aprovadas:
        raise _recusar(
            f"execução de fonte {slug} sem aprovação no catálogo, "
            "coleta não contada"
        )
    coletado_em = _validar_instante(
        resumo_execucao.get("collected_at"), "resumo de execução"
    )
    if resumo_execucao.get("publishable") is not False:
        raise _recusar(
            "resumo de execução publicável diverge do pipeline da #13, "
            "versões nascem draft e não publicáveis sem revisão própria"
        )
    erros = resumo_execucao.get("errors")
    if not isinstance(erros, list) or not all(
        isinstance(erro, str) for erro in erros
    ):
        raise _recusar("resumo de execução sem lista de erros nomeados")
    if status == "failed":
        if resumo_execucao.get("loadable") is not False or not erros:
            raise _recusar(
                "execução com falha sem erro nomeado ou declarada "
                "carregável não é evidência do pipeline"
            )
        evidencias = [
            f"execução registrada com falha na etapa "
            f"{etapa!r} para {slug} em {coletado_em}, nenhuma "
            "carga contada",
        ]
        evidencias.extend(f"erro nomeado: {erro}" for erro in erros)
        evidencias.append(motivo)
        return MedicaoIngestao(
            indicador=indicador,
            estado="execucao_com_falha_registrada",
            evidencias=tuple(evidencias),
            desconhecido_motivo=motivo,
        )
    if etapa != "load_plan" or resumo_execucao.get("loadable") is not True or erros:
        raise _recusar(
            "execução declarada íntegra sem etapa final de carga, sem "
            "carga gerável ou com erro escondido não é contada"
        )
    hashes = _validar_artefatos_brutos(
        resumo_execucao.get("artifacts"), "resumo de execução"
    )
    _validar_relatorio_qualidade(
        resumo_execucao.get("quality_report"),
        coletado_em=coletado_em,
        hashes_esperados=hashes,
        contexto="resumo de execução",
    )
    evidencias = [
        f"coleta íntegra registrada de {slug} em "
        f"{coletado_em}, com "
        f"{len(hashes)} artefatos brutos oficiais com sha256 e relatório "
        "de qualidade aprovado da mesma coleta",
        "versões da carga nascem draft e a execução não é publicável "
        "sem revisão própria, conforme o pipeline da #13",
        motivo,
    ]
    return MedicaoIngestao(
        indicador=indicador,
        estado="coleta_integra_registrada",
        evidencias=tuple(evidencias),
        desconhecido_motivo=motivo,
    )


def medir_piloto(
    artefato_cadastro: Mapping[str, Any] | None = None,
    resumo_execucao: Mapping[str, Any] | None = None,
    catalogo: tuple[CatalogEntry, ...] = CATALOG,
    recorte: RecortePiloto = RECORTE_PILOTO,
    *,
    agendamento_registrado: bool = False,
    banco_provisionado: bool = False,
) -> MedicaoPiloto:
    """Mede os três tipos principais e resume sem esconder parcial.

    Tipo complementar, páginas públicas, não entra nesta medição e
    segue no documento do piloto. O resumo é o de
    ``resumir_piloto``: parcial conhecido nomeia o principal como
    parcial e desconhecido impede declarar o piloto completo.
    """
    cadastro = medir_cadastro(artefato_cadastro, recorte)
    fontes = medir_fontes(catalogo)
    ingestao = medir_ingestao(
        resumo_execucao,
        catalogo,
        agendamento_registrado=agendamento_registrado,
        banco_provisionado=banco_provisionado,
    )
    resumo = resumir_piloto(
        [cadastro.indicador, fontes.indicador, ingestao.indicador]
    )
    return MedicaoPiloto(
        cadastro=cadastro,
        fontes=fontes,
        ingestao=ingestao,
        resumo=resumo,
    )
