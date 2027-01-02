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
  Coleta íntegra é evidência nomeada, não percentual inventado.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from app.catalog import CATALOG, validate_catalog
from app.catalog.models import CatalogEntry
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


def _validar_proveniencia_cadastro(proveniencia: Any) -> dict[str, Any]:
    if not isinstance(proveniencia, dict):
        raise _recusar("artefato de cadastro sem proveniência registrada")
    if proveniencia.get("source_name") != FONTE_CADASTRO_NOME:
        raise _recusar("proveniência fora da fonte oficial do IBGE Localidades")
    urls = proveniencia.get("source_urls")
    if (
        not isinstance(urls, list)
        or not urls
        or not all(
            isinstance(url, str)
            and url.startswith("https://servicodados.ibge.gov.br/")
            for url in urls
        )
    ):
        raise _recusar("proveniência sem as URLs oficiais do IBGE")
    coletado_em = proveniencia.get("collected_at")
    if not isinstance(coletado_em, str) or not coletado_em.strip():
        raise _recusar("proveniência sem data de coleta registrada")
    hashes = proveniencia.get("content_sha256")
    if (
        not isinstance(hashes, dict)
        or not hashes
        or not all(
            isinstance(valor, str) and _SHA256_RE.match(valor)
            for valor in hashes.values()
        )
    ):
        raise _recusar("proveniência sem sha256 do conteúdo coletado")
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
    if catalogo is not None and (
        not isinstance(catalogo, dict)
        or catalogo.get("slug") != FONTE_CADASTRO_SLUG
    ):
        raise _recusar("artefato ligado a fonte fora da IBGE Localidades")
    proveniencia = _validar_proveniencia_cadastro(artefato.get("provenance"))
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
    validate_catalog(catalogo)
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


def medir_ingestao(
    resumo_execucao: Mapping[str, Any] | None = None,
    catalogo: tuple[CatalogEntry, ...] = CATALOG,
) -> MedicaoIngestao:
    """Registra o estado da ingestão sem inventar denominador.

    O denominador deste tipo é coletas esperadas na cadência
    registrada de cada fonte aprovada. A única fonte aprovada não
    declara calendário fixo no catálogo e agendamento real e banco
    provisionado seguem pendentes na #13, então o indicador é
    ``unknown`` nomeado em qualquer estado: sem execução registrada,
    com falha nomeada ou com coleta íntegra registrada. Execução de
    fonte não aprovada ou sucesso sem hash e sem relatório íntegro é
    recusado com erro nomeado, nunca contado.
    """
    validate_catalog(catalogo)
    aprovadas = {
        e.slug: e
        for e in catalogo
        if e.kind != "portal" and e.status == STATUS_APROVADA
    }
    frequencias = "; ".join(
        f"{slug}: {entrada.update_frequency or 'sem frequência registrada'}"
        for slug, entrada in sorted(aprovadas.items())
    )
    motivo = (
        "denominador de coletas esperadas desconhecido, cadência "
        f"registrada das fontes aprovadas ({frequencias or 'nenhuma'}), "
        "agendamento real e banco provisionado pendentes na #13, "
        "percentual não estimado"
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
    if status not in ("succeeded", "failed") or not isinstance(slug, str):
        raise _recusar("resumo de execução fora da forma do pipeline")
    if slug not in aprovadas:
        raise _recusar(
            f"execução de fonte {slug} sem aprovação no catálogo, "
            "coleta não contada"
        )
    erros = resumo_execucao.get("errors")
    if not isinstance(erros, list) or not all(
        isinstance(erro, str) for erro in erros
    ):
        raise _recusar("resumo de execução sem lista de erros nomeados")
    if status == "failed":
        evidencias = [
            f"execução registrada com falha na etapa "
            f"{resumo_execucao.get('stage')!r} para {slug}, nenhuma "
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
    artefatos = resumo_execucao.get("artifacts")
    qualidade = resumo_execucao.get("quality_report")
    if (
        resumo_execucao.get("loadable") is not True
        or erros
        or not isinstance(qualidade, dict)
        or qualidade.get("ok") is not True
        or not isinstance(artefatos, list)
        or not artefatos
        or not all(
            isinstance(item, dict)
            and isinstance(item.get("url"), str)
            and item["url"].startswith("https://")
            and isinstance(item.get("sha256"), str)
            and _SHA256_RE.match(item["sha256"])
            for item in artefatos
        )
    ):
        raise _recusar(
            "execução declarada íntegra sem carga, relatório de "
            "qualidade aprovado e hash dos brutos não é contada"
        )
    evidencias = [
        f"coleta íntegra registrada de {slug} em "
        f"{resumo_execucao.get('collected_at')}, com "
        f"{len(artefatos)} artefatos brutos com sha256 e relatório "
        "de qualidade aprovado",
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
) -> MedicaoPiloto:
    """Mede os três tipos principais e resume sem esconder parcial.

    Tipo complementar, páginas públicas, não entra nesta medição e
    segue no documento do piloto. O resumo é o de
    ``resumir_piloto``: parcial conhecido nomeia o principal como
    parcial e desconhecido impede declarar o piloto completo.
    """
    cadastro = medir_cadastro(artefato_cadastro, recorte)
    fontes = medir_fontes(catalogo)
    ingestao = medir_ingestao(resumo_execucao, catalogo)
    resumo = resumir_piloto(
        [cadastro.indicador, fontes.indicador, ingestao.indicador]
    )
    return MedicaoPiloto(
        cadastro=cadastro,
        fontes=fontes,
        ingestao=ingestao,
        resumo=resumo,
    )
