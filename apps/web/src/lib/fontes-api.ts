import { cache } from "react";

/**
 * Cliente server-side da interface pública de fontes da issue #12
 * (GET /fontes e GET /fontes/ibge-localidades/rotulo).
 *
 * A URL base vem só da variável de ambiente de servidor
 * VERITASBR_API_BASE_URL, sem valor padrão e sem segredo no frontend,
 * a mesma da página de ente e da busca. Sem configuração, ou com
 * resposta fora do contrato, o resultado é "indisponível" e nenhum
 * status é exibido de memória nem inventado.
 *
 * A lista só é exibida se conferir, campo a campo, com o catálogo
 * conhecido deste corte, as 14 entradas na ordem do catálogo, só
 * IBGE Localidades aprovada para ingestão inicial com cobertura
 * parcial 5.570 de 5.571 e Brasília nomeada, os conjuntos do TSE
 * inventariados e não aprovados, as demais entradas do IBGE
 * pendentes de avaliação, URL oficial ou motivo de ausência como
 * estão e atribuição pública de catálogo só na aprovada. Qualquer
 * desvio, campo malformado ou campo extra recusa a resposta inteira.
 * O rótulo da fonte aprovada também é conferido e precisa declarar
 * published_data_label_available falso, porque atribuição de
 * catálogo não é rótulo de dado publicado, esse exige proveniência
 * com coleta registrada. Mensagem de erro da API nunca é
 * republicada, redirect não é seguido e o corpo tem teto de tamanho.
 */

export type StatusFonte =
  | "approved_initial_ingestion"
  | "inventoried_not_approved"
  | "pending_evaluation";

export type TipoFonte = "api" | "portal" | "dataset";

export interface CoberturaFonte {
  status: "partial" | "unknown";
  scope_description: string;
  missing_description: string | null;
  expected_records: number | null;
  observed_records: number | null;
  expected_total_reference: string | null;
}

export interface FonteResumo {
  slug: string;
  name: string;
  publisher: string;
  publisher_slug: string;
  kind: TipoFonte;
  status: StatusFonte;
  parent_slug: string | null;
  official_url: string | null;
  url_absence_reason: string | null;
  coverage: CoberturaFonte;
  doc_ref: string;
  public_label_available: boolean;
}

export type ResultadoFontes =
  | { estado: "ok"; fontes: FonteResumo[] }
  | { estado: "nao_configurada" }
  | { estado: "indisponivel" };

const PUBLICADOR_IBGE = "Instituto Brasileiro de Geografia e Estatística (IBGE)";
const PUBLICADOR_TSE = "Tribunal Superior Eleitoral (TSE)";
const DOC_INVENTARIO = "docs/06-fontes/inventario-fontes-oficiais.md";
const DOC_V1 = "docs/06-fontes/fontes-oficiais-brasil-v1.md";
const DOC_ELEITORAIS = "docs/06-fontes/fontes-eleitorais-2026.md";
const PORTAL_TSE = "tse-dados-abertos-2026";
const BASE_TSE = "https://dadosabertos.tse.jus.br/dataset/";
const ESCOPO_COBERTURA_TSE =
  "Brasil, Eleições Gerais de 2026, conforme o inventário; " +
  "completude só se prova na ingestão arquivo a arquivo";
const FALTA_IBGE_LOCALIDADES =
  "5.570 de 5.571 municípios divulgados na carga da #11, Brasília " +
  "como exclusão nomeada e União sem código inventado";

function coberturaDesconhecida(scope: string): CoberturaFonte {
  return {
    status: "unknown",
    scope_description: scope,
    missing_description: null,
    expected_records: null,
    observed_records: null,
    expected_total_reference: null,
  };
}

function conjuntoTse(
  slug: string,
  name: string,
  caminho: string,
): FonteResumo {
  return {
    slug,
    name,
    publisher: PUBLICADOR_TSE,
    publisher_slug: "tse",
    kind: "dataset",
    status: "inventoried_not_approved",
    parent_slug: PORTAL_TSE,
    official_url: BASE_TSE + caminho,
    url_absence_reason: null,
    coverage: coberturaDesconhecida(ESCOPO_COBERTURA_TSE),
    doc_ref: DOC_ELEITORAIS,
    public_label_available: false,
  };
}

/** Catálogo conhecido deste corte, espelho de app.catalog na API. */
const CATALOGO_ESPERADO: readonly FonteResumo[] = [
  {
    slug: "ibge-localidades",
    name: "IBGE, API de Localidades",
    publisher: PUBLICADOR_IBGE,
    publisher_slug: "ibge",
    kind: "api",
    status: "approved_initial_ingestion",
    parent_slug: null,
    official_url: "https://servicodados.ibge.gov.br/api/docs/localidades",
    url_absence_reason: null,
    coverage: {
      status: "partial",
      scope_description: "União, 27 UFs e municípios da base vigente",
      missing_description: FALTA_IBGE_LOCALIDADES,
      expected_records: 5571,
      observed_records: 5570,
      expected_total_reference:
        "docs/03-dados/cadastro-entes-federativos.md",
    },
    doc_ref: DOC_INVENTARIO,
    public_label_available: true,
  },
  {
    slug: "ibge-malhas",
    name: "IBGE, malhas territoriais",
    publisher: PUBLICADOR_IBGE,
    publisher_slug: "ibge",
    kind: "api",
    status: "pending_evaluation",
    parent_slug: null,
    official_url: null,
    url_absence_reason: "not_confirmed_in_inventory",
    coverage: coberturaDesconhecida("Não avaliada neste corte"),
    doc_ref: DOC_INVENTARIO,
    public_label_available: false,
  },
  {
    slug: "ibge-series-estatisticas",
    name: "IBGE, séries estatísticas",
    publisher: PUBLICADOR_IBGE,
    publisher_slug: "ibge",
    kind: "api",
    status: "pending_evaluation",
    parent_slug: null,
    official_url: null,
    url_absence_reason: "not_confirmed_in_inventory",
    coverage: coberturaDesconhecida("Não avaliada neste corte"),
    doc_ref: DOC_V1,
    public_label_available: false,
  },
  {
    slug: PORTAL_TSE,
    name: "TSE, Portal de Dados Abertos",
    publisher: PUBLICADOR_TSE,
    publisher_slug: "tse",
    kind: "portal",
    status: "inventoried_not_approved",
    parent_slug: null,
    official_url: "https://dadosabertos.tse.jus.br/",
    url_absence_reason: null,
    coverage: coberturaDesconhecida(
      "Não avaliada neste corte; completude se prova por conjunto, " +
        "na ingestão arquivo a arquivo",
    ),
    doc_ref: DOC_ELEITORAIS,
    public_label_available: false,
  },
  conjuntoTse("tse-candidatos-2026", "TSE, Candidatos 2026", "candidatos-2026"),
  conjuntoTse("tse-resultados-2026", "TSE, Resultados 2026", "resultados-2026"),
  conjuntoTse(
    "tse-prestacao-contas-eleitorais-2026",
    "TSE, Prestação de contas eleitorais 2026",
    "prestacao-de-contas-eleitorais-2026",
  ),
  conjuntoTse(
    "tse-prestacao-contas-partidarias-2026",
    "TSE, Prestação de contas partidárias 2026",
    "prestacao-de-contas-partidarias-2026",
  ),
  conjuntoTse("tse-partido-2026", "TSE, Partido 2026", "partido-2026"),
  conjuntoTse("tse-eleitorado-2026", "TSE, Eleitorado 2026", "eleitorado-2026"),
  conjuntoTse(
    "tse-comparecimento-abstencao-2026",
    "TSE, Comparecimento e abstenção 2026",
    "comparecimento-e-abstencao-2026",
  ),
  conjuntoTse(
    "tse-pesquisas-eleitorais-2026",
    "TSE, Pesquisas eleitorais registradas 2026",
    "pesquisas-eleitorais-2026",
  ),
  conjuntoTse(
    "tse-codigos-uf-municipios",
    "TSE e IBGE, códigos oficiais de UF e municípios",
    "codigos-oficiais-de-uf-e-municipios-segundo-o-tse-e-o-ibge",
  ),
  conjuntoTse(
    "tse-boletim-urna-2026",
    "TSE, Boletim de urna 2026",
    "resultados-2026-boletim-de-urna",
  ),
];

const LIMITE_CORPO_BYTES = 256 * 1024;

type Registro = Record<string, unknown>;

function registro(valor: unknown): Registro | null {
  return typeof valor === "object" && valor !== null && !Array.isArray(valor)
    ? (valor as Registro)
    : null;
}

/** Chaves exatamente as esperadas, campo extra ou ausente recusa. */
function chavesExatas(valor: Registro, esperadas: readonly string[]): boolean {
  const chaves = Object.keys(valor);
  return (
    chaves.length === esperadas.length &&
    esperadas.every((chave) => Object.hasOwn(valor, chave))
  );
}

function coberturaEstrita(
  valor: unknown,
  esperada: CoberturaFonte,
): CoberturaFonte | null {
  const item = registro(valor);
  if (item === null) return null;
  if (
    !chavesExatas(item, [
      "status",
      "scope_description",
      "missing_description",
      "expected_records",
      "observed_records",
      "expected_total_reference",
    ])
  ) {
    return null;
  }
  if (
    item.status !== esperada.status ||
    item.scope_description !== esperada.scope_description ||
    item.missing_description !== esperada.missing_description ||
    item.expected_records !== esperada.expected_records ||
    item.observed_records !== esperada.observed_records ||
    item.expected_total_reference !== esperada.expected_total_reference
  ) {
    return null;
  }
  return esperada;
}

function fonteEstrita(
  valor: unknown,
  esperada: FonteResumo,
): FonteResumo | null {
  const item = registro(valor);
  if (item === null) return null;
  if (
    !chavesExatas(item, [
      "slug",
      "name",
      "publisher",
      "publisher_slug",
      "kind",
      "status",
      "parent_slug",
      "official_url",
      "url_absence_reason",
      "coverage",
      "doc_ref",
      "public_label_available",
    ])
  ) {
    return null;
  }
  if (
    item.slug !== esperada.slug ||
    item.name !== esperada.name ||
    item.publisher !== esperada.publisher ||
    item.publisher_slug !== esperada.publisher_slug ||
    item.kind !== esperada.kind ||
    item.status !== esperada.status ||
    item.parent_slug !== esperada.parent_slug ||
    item.official_url !== esperada.official_url ||
    item.url_absence_reason !== esperada.url_absence_reason ||
    item.doc_ref !== esperada.doc_ref ||
    item.public_label_available !== esperada.public_label_available
  ) {
    return null;
  }
  const cobertura = coberturaEstrita(item.coverage, esperada.coverage);
  if (cobertura === null) return null;
  return { ...esperada, coverage: cobertura };
}

function listaEstrita(corpo: unknown): FonteResumo[] | null {
  const raiz = registro(corpo);
  if (raiz === null) return null;
  if (!chavesExatas(raiz, ["total", "sources"])) return null;
  if (raiz.total !== CATALOGO_ESPERADO.length) return null;
  if (!Array.isArray(raiz.sources)) return null;
  if (raiz.sources.length !== CATALOGO_ESPERADO.length) return null;
  const fontes: FonteResumo[] = [];
  for (let indice = 0; indice < CATALOGO_ESPERADO.length; indice += 1) {
    const fonte = fonteEstrita(raiz.sources[indice], CATALOGO_ESPERADO[indice]);
    if (fonte === null) return null;
    fontes.push(fonte);
  }
  return fontes;
}

/**
 * Rótulo da única fonte aprovada conferido na forma conhecida. A
 * atribuição de catálogo precisa vir disponível e o rótulo de dado
 * publicado precisa vir indisponível com o motivo de proveniência,
 * senão a página não declara nada sobre rótulo e recusa o conjunto.
 */
function rotuloAprovadoEstrito(corpo: unknown): boolean {
  const raiz = registro(corpo);
  if (raiz === null) return false;
  if (!chavesExatas(raiz, ["slug", "public_label"])) return false;
  if (raiz.slug !== "ibge-localidades") return false;
  const rotulo = registro(raiz.public_label);
  if (rotulo === null) return false;
  if (
    !chavesExatas(rotulo, [
      "available",
      "label",
      "status",
      "reason",
      "message",
      "published_data_label_available",
      "published_data_label_reason",
    ])
  ) {
    return false;
  }
  if (
    rotulo.available !== true ||
    rotulo.status !== "approved_initial_ingestion" ||
    rotulo.reason !== null ||
    rotulo.message !==
      "Atribuição de catálogo da fonte aprovada; o rótulo de um " +
        "dado publicado exige ainda o registro de proveniência " +
        "com coleta registrada" ||
    rotulo.published_data_label_available !== false ||
    rotulo.published_data_label_reason !==
      "requires_provenance_record_with_registered_collection"
  ) {
    return false;
  }
  const label = registro(rotulo.label);
  if (label === null) return false;
  if (
    !chavesExatas(label, [
      "catalog_slug",
      "source_name",
      "publisher",
      "status",
      "doc_ref",
      "source_url",
      "coverage_status",
      "coverage_text",
    ])
  ) {
    return false;
  }
  return (
    label.catalog_slug === "ibge-localidades" &&
    label.source_name === "IBGE, API de Localidades" &&
    label.publisher === PUBLICADOR_IBGE &&
    label.status === "approved_initial_ingestion" &&
    label.doc_ref === DOC_INVENTARIO &&
    label.source_url ===
      "https://servicodados.ibge.gov.br/api/docs/localidades" &&
    label.coverage_status === "partial" &&
    label.coverage_text === `Cobertura parcial: ${FALTA_IBGE_LOCALIDADES}`
  );
}

function baseDaApi(): string | null {
  const bruto = process.env.VERITASBR_API_BASE_URL?.trim();
  if (!bruto || bruto.length > 2048) return null;
  try {
    const url = new URL(bruto);
    if (url.username !== "" || url.password !== "") return null;
    if (url.search !== "" || url.hash !== "") return null;
    const local =
      url.hostname === "localhost" ||
      url.hostname === "127.0.0.1" ||
      url.hostname === "[::1]";
    if (url.protocol !== "https:" && !(local && url.protocol === "http:")) {
      return null;
    }
    return `${url.origin}${url.pathname.replace(/\/+$/, "")}`;
  } catch {
    return null;
  }
}

/** Corpo com teto de bytes, acima do teto recusa sem montar página. */
async function lerCorpoLimitado(resposta: Response): Promise<unknown> {
  const declarado = Number(resposta.headers.get("content-length"));
  if (Number.isFinite(declarado) && declarado > LIMITE_CORPO_BYTES) {
    await resposta.body?.cancel().catch(() => undefined);
    return null;
  }
  if (resposta.body === null) return null;
  const leitor = resposta.body.getReader();
  const partes: Uint8Array[] = [];
  let total = 0;
  for (;;) {
    const { done, value } = await leitor.read();
    if (done) break;
    total += value.byteLength;
    if (total > LIMITE_CORPO_BYTES) {
      await leitor.cancel().catch(() => undefined);
      return null;
    }
    partes.push(value);
  }
  const bytes = new Uint8Array(total);
  let posicao = 0;
  for (const parte of partes) {
    bytes.set(parte, posicao);
    posicao += parte.byteLength;
  }
  const texto = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  return JSON.parse(texto) as unknown;
}

/** GET somente leitura, só 200 JSON válido volta, o resto é null. */
async function buscarJson(caminho: string): Promise<unknown> {
  const base = baseDaApi();
  if (base === null) return null;
  let resposta: Response;
  try {
    resposta = await fetch(`${base}${caminho}`, {
      headers: { accept: "application/json" },
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(8000),
    });
  } catch {
    return null;
  }
  const tipoConteudo = resposta.headers.get("content-type") ?? "";
  if (
    resposta.status !== 200 ||
    !tipoConteudo.toLowerCase().startsWith("application/json")
  ) {
    await resposta.body?.cancel().catch(() => undefined);
    return null;
  }
  try {
    return await lerCorpoLimitado(resposta);
  } catch {
    return null;
  }
}

export const buscarFontes = cache(async (): Promise<ResultadoFontes> => {
  if (baseDaApi() === null) return { estado: "nao_configurada" };
  const [lista, rotulo] = await Promise.all([
    buscarJson("/fontes"),
    buscarJson("/fontes/ibge-localidades/rotulo"),
  ]);
  if (lista === null || rotulo === null) return { estado: "indisponivel" };
  const fontes = listaEstrita(lista);
  if (fontes === null || !rotuloAprovadoEstrito(rotulo)) {
    return { estado: "indisponivel" };
  }
  return { estado: "ok", fontes };
});

export const ROTULO_STATUS_FONTE: Record<StatusFonte, string> = {
  approved_initial_ingestion: "Aprovada para ingestão inicial",
  inventoried_not_approved: "Inventariada, não aprovada",
  pending_evaluation: "Pendente de avaliação",
};

export const ROTULO_TIPO_FONTE: Record<TipoFonte, string> = {
  api: "API",
  portal: "Portal",
  dataset: "Conjunto de dados",
};
