"""Catálogo inicial da issue #12, só fontes já inventariadas nos docs.

Cada entrada aponta para o documento que a sustenta (``doc_ref``). Status
reflete o que o documento dá, sem promoção por inferência:

- IBGE Localidades é a única aprovada para a ingestão inicial da Etapa 1
  (inventario-fontes-oficiais.md, recomendação 1) e já foi ingerida na #11.
- IBGE Malhas e séries estatísticas aparecem no inventário só como
  avaliação separada pendente, sem URL confirmada nos docs: entram com
  ausência nomeada e com o nome que o documento usa.
- O portal de dados abertos do TSE é a fonte-mãe dos conjuntos
  eleitorais e entra como entrada própria, espelho da linha que a
  migration 0002 cria em normalizado.sources: nenhum conjunto existe
  no banco sem existir aqui, e vice-versa.
- Conjuntos TSE das Eleições 2026 foram inventariados em
  fontes-eleitorais-2026.md, que declara não autorizar publicação por si
  só: entram como inventariados, não aprovados, filhos da fonte-mãe.
"""

from __future__ import annotations

from app.catalog.models import CatalogEntry, Coverage, Publisher

_INVENTARIO = "docs/06-fontes/inventario-fontes-oficiais.md"
_V1 = "docs/06-fontes/fontes-oficiais-brasil-v1.md"
_ELEITORAIS = "docs/06-fontes/fontes-eleitorais-2026.md"
_TSE_BASE = "https://dadosabertos.tse.jus.br/dataset/"
_CC_BY = "Creative Commons Atribuição, declarada no catálogo do TSE"
_SEM_FREQ = "not_declared_in_catalog"
_IBGE = "Instituto Brasileiro de Geografia e Estatística (IBGE)"
_TSE = "Tribunal Superior Eleitoral (TSE)"
_PORTAL_TSE = "tse-dados-abertos-2026"

# Publicadores do corte, espelho de normalizado.source_publishers e das
# versões iniciais da migration 0002.
PUBLISHERS: tuple[Publisher, ...] = (
    Publisher(slug="ibge", name=_IBGE, publisher_type="federal_agency"),
    Publisher(slug="tse", name=_TSE, publisher_type="electoral_court"),
)


def _tse(slug, name, scope, url, license_summary=_CC_BY, license_absence=None,
         frequency=None, limitations=None):
    return CatalogEntry(
        slug=slug,
        publisher=_TSE,
        publisher_slug="tse",
        name=name,
        kind="dataset",
        status="inventoried_not_approved",
        scope_description=scope,
        coverage=Coverage(
            status="unknown",
            scope_description="Brasil, Eleições Gerais de 2026, conforme o "
            "inventário; completude só se prova na ingestão arquivo a arquivo",
        ),
        doc_ref=_ELEITORAIS,
        official_url=url,
        license_summary=license_summary,
        license_absence_reason=license_absence,
        update_frequency=frequency,
        update_frequency_absence_reason=None if frequency else _SEM_FREQ,
        known_limitations=limitations,
        parent_slug=_PORTAL_TSE,
    )


CATALOG: tuple[CatalogEntry, ...] = (
    CatalogEntry(
        slug="ibge-localidades",
        publisher=_IBGE,
        publisher_slug="ibge",
        name="IBGE, API de Localidades",
        kind="api",
        status="approved_initial_ingestion",
        scope_description="Divisão territorial oficial, UFs, municípios com "
        "código de 7 dígitos, distritos e hierarquia territorial",
        coverage=Coverage(
            status="partial",
            scope_description="União, 27 UFs e municípios da base vigente",
            missing_description="5.570 de 5.571 municípios divulgados na "
            "carga da #11, Brasília como exclusão nomeada e União sem "
            "código inventado",
            expected_records=5571,
            observed_records=5570,
            expected_total_reference="docs/03-dados/cadastro-entes-federativos.md",
        ),
        doc_ref=_INVENTARIO,
        official_url="https://servicodados.ibge.gov.br/api/docs/localidades",
        license_summary="Sem licença nomeada declarada na API; dados abertos "
        "federais sob LAI e Decreto nº 8.777/2016, citando o IBGE; o "
        "inventário registra reutilização livre inclusive comercial, com "
        "ressalva a confirmar na avaliação da ficha",
        update_frequency="Sem calendário fixo, reflete a base vigente",
        known_limitations="API não informa ETag nem Last-Modified de forma "
        "confiável; coletar com hash do conteúdo",
    ),
    CatalogEntry(
        slug="ibge-malhas",
        publisher=_IBGE,
        publisher_slug="ibge",
        name="IBGE, malhas territoriais",
        kind="api",
        status="pending_evaluation",
        scope_description="Malhas territoriais em GeoJSON por API própria, "
        "citadas no inventário sem ficha própria",
        coverage=Coverage(
            status="unknown",
            scope_description="Não avaliada neste corte",
        ),
        doc_ref=_INVENTARIO,
        official_url=None,
        url_absence_reason="not_confirmed_in_inventory",
        license_summary=None,
        license_absence_reason="not_confirmed_in_inventory",
        update_frequency=None,
        update_frequency_absence_reason="not_confirmed_in_inventory",
        known_limitations="Avaliar separadamente antes de qualquer coleta, "
        "conforme fontes-oficiais-brasil-v1.md",
    ),
    CatalogEntry(
        slug="ibge-series-estatisticas",
        publisher=_IBGE,
        publisher_slug="ibge",
        name="IBGE, séries estatísticas",
        kind="api",
        status="pending_evaluation",
        scope_description="Séries estatísticas do IBGE, citadas no "
        "levantamento v1 só como avaliação separada pendente",
        coverage=Coverage(
            status="unknown",
            scope_description="Não avaliada neste corte",
        ),
        doc_ref=_V1,
        official_url=None,
        url_absence_reason="not_confirmed_in_inventory",
        license_summary=None,
        license_absence_reason="not_confirmed_in_inventory",
        update_frequency=None,
        update_frequency_absence_reason="not_confirmed_in_inventory",
        known_limitations="Nome segue o inventário, que fala só em séries "
        "estatísticas como avaliação separada; microdados estatísticos têm "
        "sigilo e termos próprios e não fazem parte da fonte de Localidades",
    ),
    CatalogEntry(
        slug=_PORTAL_TSE,
        publisher=_TSE,
        publisher_slug="tse",
        name="TSE, Portal de Dados Abertos",
        kind="portal",
        status="inventoried_not_approved",
        scope_description="Conjuntos eleitorais oficiais em arquivos abertos",
        coverage=Coverage(
            status="unknown",
            scope_description="Não avaliada neste corte; completude se "
            "prova por conjunto, na ingestão arquivo a arquivo",
        ),
        doc_ref=_ELEITORAIS,
        official_url="https://dadosabertos.tse.jus.br/",
        license_summary=None,
        license_absence_reason=_SEM_FREQ,
        update_frequency=None,
        update_frequency_absence_reason=_SEM_FREQ,
        known_limitations="Fonte-mãe dos conjuntos eleitorais deste "
        "catálogo; licença e periodicidade variam por conjunto e nunca "
        "são presumidas a partir do portal",
    ),
    _tse(
        "tse-candidatos-2026",
        "TSE, Candidatos 2026",
        "Candidaturas, bens declarados, coligações, vagas e certidões",
        _TSE_BASE + "candidatos-2026",
        frequency="4 vezes ao dia durante o ciclo, declarado no catálogo",
        limitations="Bens são declaração do candidato; certidões e fotos "
        "exigem revisão de privacidade antes de republicar",
    ),
    _tse(
        "tse-resultados-2026",
        "TSE, Resultados 2026",
        "Votação por cargo, município, zona e seção, 1º e 2º turnos",
        _TSE_BASE + "resultados-2026",
        frequency="Diária, declarada no catálogo",
        limitations="Retotalização e decisão judicial posterior podem "
        "mudar votos válidos e eleitos; marcar o instante da captura",
    ),
    _tse(
        "tse-prestacao-contas-eleitorais-2026",
        "TSE, Prestação de contas eleitorais 2026",
        "Contas de candidatos e órgãos partidários, extratos e documentos",
        _TSE_BASE + "prestacao-de-contas-eleitorais-2026",
        limitations="Metadado anterior ao pleito; completude das contas "
        "finais não provada pelo catálogo",
    ),
    _tse(
        "tse-prestacao-contas-partidarias-2026",
        "TSE, Prestação de contas partidárias 2026",
        "Contas anuais partidárias e notas fiscais",
        _TSE_BASE + "prestacao-de-contas-partidarias-2026",
        frequency="Semanal, declarada no catálogo",
        limitations="Conta anual partidária não é conta de campanha",
    ),
    _tse(
        "tse-partido-2026",
        "TSE, Partido 2026",
        "Perfil de filiação partidária da eleição de 2026",
        _TSE_BASE + "partido-2026",
        frequency="Sob demanda, declarada no catálogo",
        limitations="Filiação individual é dado pessoal e político "
        "sensível; só agregado com finalidade",
    ),
    _tse(
        "tse-eleitorado-2026",
        "TSE, Eleitorado 2026",
        "Eleitorado agregado, locais de votação e perfil por seção",
        _TSE_BASE + "eleitorado-2026",
        frequency="Sob demanda, declarada no catálogo",
        limitations="Só agregado entra; célula pequena pode reidentificar, "
        "aplicar limiar mínimo e supressão",
    ),
    _tse(
        "tse-comparecimento-abstencao-2026",
        "TSE, Comparecimento e abstenção 2026",
        "Comparecimento e abstenção agregados por local e seção",
        _TSE_BASE + "comparecimento-e-abstencao-2026",
        license_summary=None,
        license_absence=_SEM_FREQ,
        frequency="A cada eleição, declarada no catálogo",
        limitations="Licença não declarada no catálogo conferido; "
        "conferir antes de reutilizar",
    ),
    _tse(
        "tse-pesquisas-eleitorais-2026",
        "TSE, Pesquisas eleitorais registradas 2026",
        "Pesquisas registradas, contratantes, pagantes e questionários",
        _TSE_BASE + "pesquisas-eleitorais-2026",
        frequency="Diária, declarada no catálogo",
        limitations="Registro não valida qualidade nem resultado; "
        "estimativa com margem, nunca fato de votação",
    ),
    _tse(
        "tse-codigos-uf-municipios",
        "TSE e IBGE, códigos oficiais de UF e municípios",
        "Correspondência oficial entre código TSE e código IBGE",
        _TSE_BASE + "codigos-oficiais-de-uf-e-municipios-segundo-o-tse-e-o-ibge",
        frequency="Sob demanda, declarada no catálogo",
        limitations="Única ponte autorizada entre município eleitoral e "
        "município IBGE; não correspondido fica nomeado, nunca aproximado",
    ),
    _tse(
        "tse-boletim-urna-2026",
        "TSE, Boletim de urna 2026",
        "Boletins de urna por UF e turno, com hash SHA2 da fonte",
        _TSE_BASE + "resultados-2026-boletim-de-urna",
        limitations="Conjunto de apoio e auditoria, fora do primeiro "
        "recorte de publicação do inventário",
    ),
)


def validate_catalog(
    catalog: tuple[CatalogEntry, ...] = CATALOG,
    publishers: tuple[Publisher, ...] = PUBLISHERS,
) -> None:
    slugs = [entry.slug for entry in catalog]
    if len(slugs) != len(set(slugs)):
        raise ValueError("slug duplicado no catálogo")
    publisher_slugs = [publisher.slug for publisher in publishers]
    if len(publisher_slugs) != len(set(publisher_slugs)):
        raise ValueError("slug de publicador duplicado no catálogo")
    for publisher in publishers:
        publisher.validate()
    by_slug = {entry.slug: entry for entry in catalog}
    publisher_names = {publisher.slug: publisher.name for publisher in publishers}
    for entry in catalog:
        entry.validate()
        if publisher_names.get(entry.publisher_slug) != entry.publisher:
            raise ValueError(
                f"publicador de {entry.slug} diverge do cadastro de "
                "publicadores"
            )
        if entry.parent_slug is not None:
            parent = by_slug.get(entry.parent_slug)
            if parent is None:
                raise ValueError(
                    f"fonte-mãe {entry.parent_slug} de {entry.slug} fora "
                    "do catálogo"
                )
            if parent.is_dataset:
                raise ValueError("fonte-mãe de conjunto não é conjunto")
            if parent.publisher_slug != entry.publisher_slug:
                raise ValueError(
                    "conjunto e fonte-mãe têm publicadores diferentes"
                )


def get_entry(slug: str) -> CatalogEntry:
    for entry in CATALOG:
        if entry.slug == slug:
            return entry
    raise KeyError(f"fonte fora do catálogo: {slug}")
