import { cache } from "react";

/**
 * Cliente server-side da API pública de entes (GET /entes/{codigo}).
 *
 * A URL base vem só da variável de ambiente de servidor
 * VERITASBR_API_BASE_URL, sem valor padrão e sem segredo no frontend.
 * Sem configuração, ou com resposta fora do contrato, o resultado é
 * "indisponível" e nenhum dado é inventado para preencher a página.
 *
 * A resposta 200 só é exibida se conferir, campo a campo, com a forma
 * conhecida do contrato da API de entes, a mesma que o gate da API
 * aplica ao artefato, fonte IBGE Localidades com as URLs oficiais
 * exatas, hashes sha256 dos dois endpoints, coleta plausível e não
 * futura, cobertura parcial 5.570 de 5.571 com a exclusão nomeada de
 * Brasília, identidade do ente igual ao código pedido, hierarquia e
 * vigência só nas formas que a fonte informa. Qualquer desvio, campo
 * malformado ou campo extra recusa a resposta inteira com estado
 * indisponível, nada é descartado em silêncio nem preenchido com
 * padrão inventado. Mensagem de erro da API nunca é republicada, os
 * textos de estado são locais e fixos. Redirect não é seguido e o
 * corpo da resposta tem teto de tamanho.
 */

export type TipoEnte = "union" | "state" | "federal_district" | "municipality";

export interface EnteResumo {
  type_code: TipoEnte;
  official_name: string;
  short_name: string | null;
  ibge_code: string | null;
}

export interface Proveniencia {
  source_name: string;
  source_urls: string[];
  collected_at: string;
  coverage_note: string;
  content_sha256: Record<string, string>;
}

export interface ExcluidoNomeado {
  ibge_code: string;
  name: string;
  reason: string;
}

export interface Cobertura {
  status: "partial";
  text: string;
  excluded: ExcluidoNomeado[];
}

export interface EnteDetalhe extends EnteResumo {
  valid_from: null;
  valid_to: null;
  valid_precision: "unknown";
  absence_reason: "not_provided_by_source";
  parent: EnteResumo | null;
  children_count: number;
  alias: string | null;
  alias_note: string | null;
  proveniencia: Proveniencia;
  cobertura: Cobertura;
}

export type ResultadoEnte =
  | { estado: "ok"; ente: EnteDetalhe }
  | { estado: "nao_configurada" }
  | { estado: "indisponivel" }
  | { estado: "codigo_invalido" }
  | { estado: "nao_encontrado" }
  | {
      estado: "excluido_nomeado";
      excluido: ExcluidoNomeado;
      enteDistrital: EnteResumo;
    };

/** Forma conhecida do contrato, espelho do gate da API de entes. */
const FONTE_ESPERADA = "IBGE, API de Localidades";
const URLS_ESPERADAS = [
  "https://servicodados.ibge.gov.br/api/v1/localidades/estados",
  "https://servicodados.ibge.gov.br/api/v1/localidades/municipios",
] as const;
const NOTA_COBERTURA_ESPERADA =
  "base vigente na data da coleta, sem vigência histórica; " +
  "cobertura histórica não é afirmada";
const TEXTO_COBERTURA_ESPERADO =
  "Cobertura parcial: 5570 de 5571 localidades do endpoint de " +
  "municípios servidas como município; exclusões nomeadas: Brasília";
const EXCLUIDO_ESPERADO: ExcluidoNomeado = {
  ibge_code: "5300108",
  name: "Brasília",
  reason:
    "localidade listada pela API entre os municípios, " +
    "mas Brasília não é município; o Distrito Federal " +
    "já é o ente distrital de código 53",
};
const ALIAS_UNIAO = "uniao";
const NOTA_ALIAS_ESPERADA =
  "Alias de rota, a União não tem código IBGE e nenhum foi " +
  "inventado para ela";
const CODIGO_DF = "53";

/** Conjunto real de UFs, código IBGE para sigla e nome oficial. */
const UF_POR_CODIGO: Record<string, { sigla: string; nome: string }> = {
  "11": { sigla: "RO", nome: "Rondônia" },
  "12": { sigla: "AC", nome: "Acre" },
  "13": { sigla: "AM", nome: "Amazonas" },
  "14": { sigla: "RR", nome: "Roraima" },
  "15": { sigla: "PA", nome: "Pará" },
  "16": { sigla: "AP", nome: "Amapá" },
  "17": { sigla: "TO", nome: "Tocantins" },
  "21": { sigla: "MA", nome: "Maranhão" },
  "22": { sigla: "PI", nome: "Piauí" },
  "23": { sigla: "CE", nome: "Ceará" },
  "24": { sigla: "RN", nome: "Rio Grande do Norte" },
  "25": { sigla: "PB", nome: "Paraíba" },
  "26": { sigla: "PE", nome: "Pernambuco" },
  "27": { sigla: "AL", nome: "Alagoas" },
  "28": { sigla: "SE", nome: "Sergipe" },
  "29": { sigla: "BA", nome: "Bahia" },
  "31": { sigla: "MG", nome: "Minas Gerais" },
  "32": { sigla: "ES", nome: "Espírito Santo" },
  "33": { sigla: "RJ", nome: "Rio de Janeiro" },
  "35": { sigla: "SP", nome: "São Paulo" },
  "41": { sigla: "PR", nome: "Paraná" },
  "42": { sigla: "SC", nome: "Santa Catarina" },
  "43": { sigla: "RS", nome: "Rio Grande do Sul" },
  "50": { sigla: "MS", nome: "Mato Grosso do Sul" },
  "51": { sigla: "MT", nome: "Mato Grosso" },
  "52": { sigla: "GO", nome: "Goiás" },
  "53": { sigla: "DF", nome: "Distrito Federal" },
};

const LIMITE_CORPO_BYTES = 256 * 1024;
const LIMITE_NOME = 120;
const LIMITE_ID = 100;
/** Código pedido além disso é inválido sem nem chamar a API. */
const LIMITE_CODIGO_PEDIDO = 16;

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

/** Chaves só dentro do conjunto permitido, campo extra recusa. */
function chavesPermitidas(
  valor: Registro,
  permitidas: readonly string[],
): boolean {
  return Object.keys(valor).every((chave) => permitidas.includes(chave));
}

/** Texto exibível com teto, sem espaços nas bordas nem controle. */
function textoLimitado(valor: unknown, limite: number): string | null {
  if (typeof valor !== "string") return null;
  if (valor.length === 0 || valor.length > limite) return null;
  if (valor !== valor.trim()) return null;
  // Caracteres de controle não fazem parte de nome oficial.
  if (/[\u0000-\u001f\u007f]/.test(valor)) return null;
  return valor;
}

function contagem(valor: unknown): number | null {
  return typeof valor === "number" &&
    Number.isInteger(valor) &&
    valor >= 0 &&
    valor <= 100000
    ? valor
    : null;
}

/**
 * Resumo de ente conferido por tipo. União só sem código e sem sigla,
 * UF só no conjunto real com sigla e nome correspondentes, DF só no
 * 53, município só com 7 dígitos fora do DF e sem sigla. Qualquer
 * desvio retorna null e recusa a resposta inteira.
 */
function resumoEstrito(valor: unknown): EnteResumo | null {
  const item = registro(valor);
  if (item === null) return null;
  if (
    !chavesPermitidas(item, [
      "id",
      "type_code",
      "official_name",
      "short_name",
      "ibge_code",
      "parent_id",
    ])
  ) {
    return null;
  }
  if ("id" in item && textoLimitado(item.id, LIMITE_ID) === null) return null;
  if (
    "parent_id" in item &&
    item.parent_id !== null &&
    textoLimitado(item.parent_id, LIMITE_ID) === null
  ) {
    return null;
  }
  const nome = textoLimitado(item.official_name, LIMITE_NOME);
  if (nome === null) return null;

  if (item.type_code === "union") {
    if (nome !== "União" || item.ibge_code !== null || item.short_name !== null) {
      return null;
    }
    if ("parent_id" in item && item.parent_id !== null) return null;
    return {
      type_code: "union",
      official_name: nome,
      short_name: null,
      ibge_code: null,
    };
  }

  if (item.type_code === "state" || item.type_code === "federal_district") {
    const codigo = item.ibge_code;
    if (typeof codigo !== "string") return null;
    const uf = UF_POR_CODIGO[codigo];
    if (uf === undefined) return null;
    if ((item.type_code === "federal_district") !== (codigo === CODIGO_DF)) {
      return null;
    }
    if (item.short_name !== uf.sigla || nome !== uf.nome) return null;
    return {
      type_code: item.type_code,
      official_name: nome,
      short_name: uf.sigla,
      ibge_code: codigo,
    };
  }

  if (item.type_code === "municipality") {
    const codigo = item.ibge_code;
    if (typeof codigo !== "string" || !/^\d{7}$/.test(codigo)) return null;
    if (codigo === EXCLUIDO_ESPERADO.ibge_code) return null;
    // O DF não tem municípios, prefixo 53 não é município servido.
    const prefixo = codigo.slice(0, 2);
    if (prefixo === CODIGO_DF || UF_POR_CODIGO[prefixo] === undefined) {
      return null;
    }
    if (item.short_name !== null) return null;
    return {
      type_code: "municipality",
      official_name: nome,
      short_name: null,
      ibge_code: codigo,
    };
  }

  return null;
}

/** Coleta ISO com fuso, plausível desde 2020 e não futura. */
function coletaPlausivel(valor: unknown): string | null {
  if (typeof valor !== "string" || valor.length > 40) return null;
  const partes =
    /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.\d{1,6})?(Z|[+-]\d{2}:\d{2})$/.exec(
      valor,
    );
  if (partes === null) return null;
  const [, ano, mes, dia, hora, minuto, segundo, fuso] = partes;
  const anoNum = Number(ano);
  const mesNum = Number(mes);
  const diaNum = Number(dia);
  if (mesNum < 1 || mesNum > 12) return null;
  const diasNoMes = new Date(Date.UTC(anoNum, mesNum, 0)).getUTCDate();
  if (diaNum < 1 || diaNum > diasNoMes) return null;
  if (Number(hora) > 23 || Number(minuto) > 59 || Number(segundo) > 60) {
    return null;
  }
  if (fuso !== "Z") {
    const [fusoHora, fusoMinuto] = fuso.slice(1).split(":").map(Number);
    if (fusoHora > 14 || fusoMinuto > 59) return null;
  }
  const instante = Date.parse(valor);
  if (Number.isNaN(instante)) return null;
  const inicioPlausivel = Date.UTC(2020, 0, 1);
  const folgaRelogioMs = 5 * 60 * 1000;
  if (instante < inicioPlausivel || instante > Date.now() + folgaRelogioMs) {
    return null;
  }
  return valor;
}

function hashesEsperados(valor: unknown): Record<string, string> | null {
  const hashes = registro(valor);
  if (hashes === null) return null;
  if (!chavesExatas(hashes, URLS_ESPERADAS)) return null;
  const resultado: Record<string, string> = {};
  for (const url of URLS_ESPERADAS) {
    const hash = hashes[url];
    if (typeof hash !== "string" || !/^[0-9a-f]{64}$/.test(hash)) return null;
    resultado[url] = hash;
  }
  return resultado;
}

function provenienciaEstrita(valor: unknown): Proveniencia | null {
  const prov = registro(valor);
  if (prov === null) return null;
  if (
    !chavesExatas(prov, [
      "source_name",
      "source_urls",
      "collected_at",
      "content_sha256",
      "coverage_note",
    ])
  ) {
    return null;
  }
  if (prov.source_name !== FONTE_ESPERADA) return null;
  const urlsProv: unknown = prov.source_urls;
  if (
    !Array.isArray(urlsProv) ||
    urlsProv.length !== URLS_ESPERADAS.length ||
    !URLS_ESPERADAS.every((url, indice) => urlsProv[indice] === url)
  ) {
    return null;
  }
  if (prov.coverage_note !== NOTA_COBERTURA_ESPERADA) return null;
  const coletadaEm = coletaPlausivel(prov.collected_at);
  if (coletadaEm === null) return null;
  const hashes = hashesEsperados(prov.content_sha256);
  if (hashes === null) return null;
  return {
    source_name: FONTE_ESPERADA,
    source_urls: [...URLS_ESPERADAS],
    collected_at: coletadaEm,
    coverage_note: NOTA_COBERTURA_ESPERADA,
    content_sha256: hashes,
  };
}

function excluidoEstrito(valor: unknown): ExcluidoNomeado | null {
  const item = registro(valor);
  if (item === null) return null;
  if (!chavesExatas(item, ["ibge_code", "name", "reason"])) return null;
  if (
    item.ibge_code !== EXCLUIDO_ESPERADO.ibge_code ||
    item.name !== EXCLUIDO_ESPERADO.name ||
    item.reason !== EXCLUIDO_ESPERADO.reason
  ) {
    return null;
  }
  return { ...EXCLUIDO_ESPERADO };
}

function contagensExatas(
  valor: unknown,
  esperado: Record<string, number>,
): boolean {
  const contagens = registro(valor);
  if (contagens === null) return false;
  if (!chavesExatas(contagens, Object.keys(esperado))) return false;
  return Object.entries(esperado).every(
    ([chave, numero]) => contagem(contagens[chave]) === numero,
  );
}

function coberturaEstrita(valor: unknown): Cobertura | null {
  const cob = registro(valor);
  if (cob === null) return null;
  if (
    !chavesExatas(cob, [
      "status",
      "text",
      "loaded_counts",
      "source_counts",
      "excluded",
    ])
  ) {
    return null;
  }
  if (cob.status !== "partial" || cob.text !== TEXTO_COBERTURA_ESPERADO) {
    return null;
  }
  if (
    !contagensExatas(cob.loaded_counts, {
      union: 1,
      state: 26,
      federal_district: 1,
      municipality: 5570,
    })
  ) {
    return null;
  }
  if (
    !contagensExatas(cob.source_counts, {
      estados_endpoint: 27,
      municipios_endpoint: 5571,
    })
  ) {
    return null;
  }
  if (!Array.isArray(cob.excluded) || cob.excluded.length !== 1) return null;
  const excluido = excluidoEstrito(cob.excluded[0]);
  if (excluido === null) return null;
  return { status: "partial", text: TEXTO_COBERTURA_ESPERADO, excluded: [excluido] };
}

function urlsDoRotuloConferem(valor: unknown): boolean {
  return (
    Array.isArray(valor) &&
    valor.length === URLS_ESPERADAS.length &&
    URLS_ESPERADAS.every((url, indice) => valor[indice] === url)
  );
}

/**
 * Bloco dataset na forma conhecida, com o rótulo de dado publicado
 * sustentado pela proveniência. Rótulo ausente ou falso recusa.
 */
function datasetEstrito(
  valor: unknown,
): { proveniencia: Proveniencia; cobertura: Cobertura } | null {
  const bloco = registro(valor);
  if (bloco === null) return null;
  if (
    !chavesPermitidas(bloco, [
      "status",
      "provenance",
      "coverage",
      "published_data_label_available",
      "published_data_label",
    ])
  ) {
    return null;
  }
  if (bloco.status !== "available") return null;
  if (bloco.published_data_label_available !== true) return null;
  const proveniencia = provenienciaEstrita(bloco.provenance);
  if (proveniencia === null) return null;
  const cobertura = coberturaEstrita(bloco.coverage);
  if (cobertura === null) return null;
  if ("published_data_label" in bloco) {
    const rotulo = registro(bloco.published_data_label);
    if (rotulo === null) return null;
    if (
      !chavesExatas(rotulo, [
        "source_name",
        "source_urls",
        "collected_at",
        "content_sha256",
        "coverage_status",
        "coverage_text",
      ])
    ) {
      return null;
    }
    const hashes = hashesEsperados(rotulo.content_sha256);
    if (
      rotulo.source_name !== proveniencia.source_name ||
      rotulo.collected_at !== proveniencia.collected_at ||
      rotulo.coverage_status !== cobertura.status ||
      rotulo.coverage_text !== cobertura.text ||
      hashes === null ||
      !URLS_ESPERADAS.every(
        (url) => hashes[url] === proveniencia.content_sha256[url],
      ) ||
      !urlsDoRotuloConferem(rotulo.source_urls)
    ) {
      return null;
    }
  }
  return { proveniencia, cobertura };
}

/**
 * Detalhe só é aceito se for o ente pedido, com tipo, código, pai,
 * filhos e vigência coerentes com o contrato. Pai malformado, filho
 * ausente, vigência inventada ou ente trocado recusam a resposta
 * inteira, nenhum padrão é inventado.
 */
function detalheEstrito(
  valor: unknown,
  codigoPedido: string,
): EnteDetalhe | null {
  const item = registro(valor);
  if (item === null) return null;
  if (
    !chavesPermitidas(item, [
      "id",
      "type_code",
      "official_name",
      "short_name",
      "ibge_code",
      "parent_id",
      "valid_from",
      "valid_to",
      "valid_precision",
      "absence_reason",
      "parent",
      "children_count",
      "dataset",
      "alias",
      "alias_note",
    ])
  ) {
    return null;
  }
  const resumoDoDetalhe: Registro = {};
  for (const chave of [
    "id",
    "type_code",
    "official_name",
    "short_name",
    "ibge_code",
    "parent_id",
  ]) {
    if (chave in item) resumoDoDetalhe[chave] = item[chave];
  }
  const base = resumoEstrito(resumoDoDetalhe);
  if (base === null) return null;
  // Vigência só na forma ausente que a fonte informa.
  if (
    item.valid_from !== null ||
    item.valid_to !== null ||
    item.valid_precision !== "unknown" ||
    item.absence_reason !== "not_provided_by_source"
  ) {
    return null;
  }
  const filhos = contagem(item.children_count);
  if (filhos === null) return null;
  const dataset = datasetEstrito(item.dataset);
  if (dataset === null) return null;

  const paiBruto = item.parent;
  const pai = paiBruto === null ? null : resumoEstrito(paiBruto);
  if (paiBruto !== null && pai === null) return null;
  // Vínculo pai declarado no detalhe confere com o pai exibido.
  if ("parent_id" in item) {
    if (base.type_code === "union") {
      if (item.parent_id !== null) return null;
    } else if (textoLimitado(item.parent_id, LIMITE_ID) === null) {
      return null;
    }
    const paiRegistro = registro(paiBruto);
    if (
      paiRegistro !== null &&
      "id" in paiRegistro &&
      paiRegistro.id !== item.parent_id
    ) {
      return null;
    }
  }

  let alias: string | null = null;
  let aliasNote: string | null = null;
  if (codigoPedido === ALIAS_UNIAO) {
    if (base.type_code !== "union" || pai !== null) return null;
    if (item.alias !== ALIAS_UNIAO || item.alias_note !== NOTA_ALIAS_ESPERADA) {
      return null;
    }
    // União com as 27 UFs carregadas da cobertura conferida.
    if (filhos !== 27) return null;
    alias = ALIAS_UNIAO;
    aliasNote = NOTA_ALIAS_ESPERADA;
  } else if (/^\d{2}$/.test(codigoPedido)) {
    if (base.ibge_code !== codigoPedido) return null;
    const tipoEsperado =
      codigoPedido === CODIGO_DF ? "federal_district" : "state";
    if (base.type_code !== tipoEsperado) return null;
    if (pai === null || pai.type_code !== "union") return null;
    if (codigoPedido === CODIGO_DF ? filhos !== 0 : filhos < 1) return null;
    if ("alias" in item || "alias_note" in item) return null;
  } else if (/^\d{7}$/.test(codigoPedido)) {
    if (base.type_code !== "municipality" || base.ibge_code !== codigoPedido) {
      return null;
    }
    if (
      pai === null ||
      pai.type_code !== "state" ||
      pai.ibge_code !== codigoPedido.slice(0, 2)
    ) {
      return null;
    }
    if (filhos !== 0) return null;
    if ("alias" in item || "alias_note" in item) return null;
  } else {
    // Código fora do formato não tem detalhe válido para exibir.
    return null;
  }

  return {
    ...base,
    valid_from: null,
    valid_to: null,
    valid_precision: "unknown",
    absence_reason: "not_provided_by_source",
    parent: pai,
    children_count: filhos,
    alias,
    alias_note: aliasNote,
    proveniencia: dataset.proveniencia,
    cobertura: dataset.cobertura,
  };
}

/**
 * Só o código do erro é lido, a mensagem da API nunca é republicada.
 * Na exclusão nomeada, o objeto precisa conferir com a exclusão
 * conhecida, senão o estado é indisponível.
 */
function codigoDoErro(corpo: unknown): { code: string; corpoErro: Registro } | null {
  const raiz = registro(corpo);
  if (raiz === null) return null;
  const erro = registro(raiz.error);
  if (erro === null) return null;
  const code = textoLimitado(erro.code, 64);
  if (code === null) return null;
  return { code, corpoErro: erro };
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

function formatoValido(codigo: string): boolean {
  return codigo === ALIAS_UNIAO || /^\d{2}$/.test(codigo) || /^\d{7}$/.test(codigo);
}

export const buscarEnte = cache(
  async (codigoBruto: string): Promise<ResultadoEnte> => {
    const codigo = codigoBruto.trim().toLowerCase();
    if (codigo.length > LIMITE_CODIGO_PEDIDO) {
      return { estado: "codigo_invalido" };
    }
    const base = baseDaApi();
    if (base === null) return { estado: "nao_configurada" };

    let resposta: Response;
    try {
      resposta = await fetch(`${base}/entes/${encodeURIComponent(codigo)}`, {
        headers: { accept: "application/json" },
        cache: "no-store",
        redirect: "error",
        signal: AbortSignal.timeout(8000),
      });
    } catch {
      return { estado: "indisponivel" };
    }
    if (resposta.status >= 300 && resposta.status < 400) {
      await resposta.body?.cancel().catch(() => undefined);
      return { estado: "indisponivel" };
    }
    const tipoConteudo = resposta.headers.get("content-type") ?? "";
    if (!tipoConteudo.toLowerCase().startsWith("application/json")) {
      await resposta.body?.cancel().catch(() => undefined);
      return { estado: "indisponivel" };
    }

    let corpo: unknown;
    try {
      corpo = await lerCorpoLimitado(resposta);
    } catch {
      return { estado: "indisponivel" };
    }
    if (corpo === null) return { estado: "indisponivel" };

    if (resposta.status === 200) {
      const ente = detalheEstrito(corpo, codigo);
      return ente === null
        ? { estado: "indisponivel" }
        : { estado: "ok", ente };
    }

    const erro = codigoDoErro(corpo);
    if (erro === null) return { estado: "indisponivel" };
    if (
      resposta.status === 422 &&
      erro.code === "invalid_ibge_code" &&
      !formatoValido(codigo)
    ) {
      return { estado: "codigo_invalido" };
    }
    if (
      resposta.status === 404 &&
      erro.code === "ente_excluded_named" &&
      codigo === EXCLUIDO_ESPERADO.ibge_code
    ) {
      const excluido = excluidoEstrito(erro.corpoErro.excluded);
      if (excluido === null) return { estado: "indisponivel" };
      // Link ao DF montado do dado validado, a exclusão conferida
      // nomeia o Distrito Federal de código 53 como ente distrital.
      const ufDf = UF_POR_CODIGO[CODIGO_DF];
      return {
        estado: "excluido_nomeado",
        excluido,
        enteDistrital: {
          type_code: "federal_district",
          official_name: ufDf.nome,
          short_name: ufDf.sigla,
          ibge_code: CODIGO_DF,
        },
      };
    }
    if (
      resposta.status === 404 &&
      erro.code === "ente_not_found" &&
      formatoValido(codigo) &&
      codigo !== EXCLUIDO_ESPERADO.ibge_code
    ) {
      return { estado: "nao_encontrado" };
    }
    // 503 da API e qualquer outra falha viram dado indisponível,
    // sem fingir ausência nem presença de dado.
    return { estado: "indisponivel" };
  },
);

export const ROTULO_TIPO: Record<TipoEnte, string> = {
  union: "União",
  state: "Estado",
  federal_district: "Distrito Federal",
  municipality: "Município",
};

/** Rota só de código já validado, com encode por defesa em profundidade. */
export function rotaDoEnte(ente: EnteResumo): string | null {
  // Só os campos do resumo entram na conferência, campos extras de
  // quem chama, como a sigla da UF do resultado de busca, não vazam.
  const conferido = resumoEstrito({
    type_code: ente.type_code,
    official_name: ente.official_name,
    short_name: ente.short_name,
    ibge_code: ente.ibge_code,
  });
  if (conferido === null) return null;
  if (conferido.type_code === "union") return `/entes/${ALIAS_UNIAO}`;
  if (conferido.ibge_code === null) return null;
  return `/entes/${encodeURIComponent(conferido.ibge_code)}`;
}

/**
 * Busca pública de entes por nome ou código, issue #14, sobre a lista
 * já existente GET /entes da API própria, sem provedor novo e sem
 * fornecedor novo. A API não tem filtro por nome, então a busca lê a
 * lista paginada inteira no servidor, valida proveniência, cobertura
 * e hierarquia do conjunto inteiro na mesma forma estrita do detalhe
 * e só então filtra pelo termo, com os mesmos critérios para todos os
 * entes. Sem ranking e sem pontuação, a ordem é a do cadastro servido.
 *
 * As páginas da lista podem vir do cache de dados do servidor por até
 * uma hora, para uma busca não virar dezenas de chamadas repetidas à
 * API própria. A página de cada ente continua conferindo ao vivo, sem
 * cache, e a proveniência exibida na busca é a da coleta validada.
 */

export interface EnteResultadoBusca extends EnteResumo {
  /** Sigla da UF do ente, derivada do código validado, nula na União. */
  sigla_uf: string | null;
}

export type ResultadoBuscaEntes =
  | {
      estado: "ok";
      resultados: EnteResultadoBusca[];
      totalResultados: number;
      /** Exclusão nomeada que corresponde ao termo, como Brasília. */
      excluidoCorrespondente: ExcluidoNomeado | null;
      proveniencia: Proveniencia;
      cobertura: Cobertura;
    }
  | { estado: "nao_configurada" }
  | { estado: "indisponivel" }
  | { estado: "termo_invalido" };

/** Teto de resultados exibidos, o total encontrado é sempre dito. */
export const LIMITE_RESULTADOS_BUSCA = 50;

const TOTAL_ENTES_ESPERADO = 5598;
const TAMANHO_PAGINA_LISTA = 200;
const TOTAL_PAGINAS_LISTA = Math.ceil(
  TOTAL_ENTES_ESPERADO / TAMANHO_PAGINA_LISTA,
);
const PAGINAS_EM_PARALELO = 6;
const PRAZO_BUSCA_MS = 20000;
const TERMO_MINIMO = 3;
const TERMO_MAXIMO = 80;

/** Minúsculas sem acento e espaços colapsados, para comparar nomes. */
export function normalizarTextoBusca(texto: string): string {
  return texto
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/\s+/g, " ")
    .trim();
}

/**
 * Termo aceito, nome com pelo menos 3 caracteres de letras, números,
 * espaço, hífen, apóstrofo ou ponto, ou código IBGE exato de 2 ou 7
 * dígitos. Fora disso é termo inválido e a API nem é chamada.
 */
export function termoBuscaValido(termoBruto: string): boolean {
  const termo = termoBruto.trim();
  if (/^\d{2}$/.test(termo) || /^\d{7}$/.test(termo)) return true;
  if (termo.length < TERMO_MINIMO || termo.length > TERMO_MAXIMO) {
    return false;
  }
  if (!/^[\p{L}\p{N} .'-]+$/u.test(termo)) return false;
  return normalizarTextoBusca(termo).length >= TERMO_MINIMO;
}

interface ItemLista {
  id: string;
  parent_id: string | null;
  resumo: EnteResumo;
}

interface PaginaLista {
  itens: ItemLista[];
  proveniencia: Proveniencia;
  cobertura: Cobertura;
}

/**
 * Página da lista só na forma conhecida do contrato, total, paginação,
 * filtros vazios e itens com chaves exatas. Qualquer desvio recusa a
 * busca inteira como indisponível.
 */
function paginaListaEstrita(
  valor: unknown,
  paginaPedida: number,
): PaginaLista | null {
  const raiz = registro(valor);
  if (raiz === null) return null;
  if (
    !chavesExatas(raiz, [
      "total",
      "pagina",
      "por_pagina",
      "total_paginas",
      "filters",
      "items",
      "dataset",
    ])
  ) {
    return null;
  }
  if (
    raiz.total !== TOTAL_ENTES_ESPERADO ||
    raiz.pagina !== paginaPedida ||
    raiz.por_pagina !== TAMANHO_PAGINA_LISTA ||
    raiz.total_paginas !== TOTAL_PAGINAS_LISTA
  ) {
    return null;
  }
  const filtros = registro(raiz.filters);
  if (
    filtros === null ||
    !chavesExatas(filtros, ["tipo", "uf"]) ||
    filtros.tipo !== null ||
    filtros.uf !== null
  ) {
    return null;
  }
  const esperadoNaPagina =
    paginaPedida < TOTAL_PAGINAS_LISTA
      ? TAMANHO_PAGINA_LISTA
      : TOTAL_ENTES_ESPERADO - TAMANHO_PAGINA_LISTA * (TOTAL_PAGINAS_LISTA - 1);
  if (!Array.isArray(raiz.items) || raiz.items.length !== esperadoNaPagina) {
    return null;
  }
  const dataset = datasetEstrito(raiz.dataset);
  if (dataset === null) return null;
  const itens: ItemLista[] = [];
  for (const bruto of raiz.items) {
    const item = registro(bruto);
    if (item === null) return null;
    if (
      !chavesExatas(item, [
        "id",
        "type_code",
        "official_name",
        "short_name",
        "ibge_code",
        "parent_id",
      ])
    ) {
      return null;
    }
    const id = textoLimitado(item.id, LIMITE_ID);
    if (id === null) return null;
    const parentId =
      item.parent_id === null ? null : textoLimitado(item.parent_id, LIMITE_ID);
    if (item.parent_id !== null && parentId === null) return null;
    const resumo = resumoEstrito(item);
    if (resumo === null) return null;
    itens.push({ id, parent_id: parentId, resumo });
  }
  return { itens, ...dataset };
}

async function buscarPaginaLista(
  base: string,
  pagina: number,
  prazoFinal: number,
): Promise<PaginaLista | null> {
  const restante = prazoFinal - Date.now();
  if (restante <= 0) return null;
  let resposta: Response;
  try {
    resposta = await fetch(
      `${base}/entes?pagina=${pagina}&por_pagina=${TAMANHO_PAGINA_LISTA}`,
      {
        headers: { accept: "application/json" },
        next: { revalidate: 3600 },
        redirect: "error",
        signal: AbortSignal.timeout(Math.min(8000, restante)),
      },
    );
  } catch {
    return null;
  }
  if (resposta.status !== 200) {
    await resposta.body?.cancel().catch(() => undefined);
    return null;
  }
  const tipoConteudo = resposta.headers.get("content-type") ?? "";
  if (!tipoConteudo.toLowerCase().startsWith("application/json")) {
    await resposta.body?.cancel().catch(() => undefined);
    return null;
  }
  let corpo: unknown;
  try {
    corpo = await lerCorpoLimitado(resposta);
  } catch {
    return null;
  }
  if (corpo === null) return null;
  return paginaListaEstrita(corpo, pagina);
}

/**
 * Conjunto inteiro conferido, contagens por tipo iguais às da
 * cobertura validada, ids e códigos únicos, pai de cada ente coerente
 * com o tipo e com o prefixo do código. Município órfão, pai trocado
 * ou duplicado recusa a busca inteira.
 */
function conjuntoListaValido(itens: ItemLista[]): boolean {
  if (itens.length !== TOTAL_ENTES_ESPERADO) return false;
  const porId = new Map<string, ItemLista>();
  const codigos = new Set<string>();
  const contagens: Record<TipoEnte, number> = {
    union: 0,
    state: 0,
    federal_district: 0,
    municipality: 0,
  };
  for (const item of itens) {
    if (porId.has(item.id)) return false;
    porId.set(item.id, item);
    contagens[item.resumo.type_code] += 1;
    const codigo = item.resumo.ibge_code;
    if (codigo !== null) {
      if (codigos.has(codigo)) return false;
      codigos.add(codigo);
    }
  }
  if (
    contagens.union !== 1 ||
    contagens.state !== 26 ||
    contagens.federal_district !== 1 ||
    contagens.municipality !== 5570
  ) {
    return false;
  }
  const uniao = itens.find((item) => item.resumo.type_code === "union");
  if (uniao === undefined || uniao.parent_id !== null) return false;
  for (const item of itens) {
    const { type_code: tipo, ibge_code: codigo } = item.resumo;
    if (tipo === "union") continue;
    if (item.parent_id === null) return false;
    const pai = porId.get(item.parent_id);
    if (pai === undefined) return false;
    if (tipo === "state" || tipo === "federal_district") {
      if (pai.resumo.type_code !== "union") return false;
    } else {
      if (codigo === null) return false;
      if (
        pai.resumo.type_code !== "state" ||
        pai.resumo.ibge_code !== codigo.slice(0, 2)
      ) {
        return false;
      }
    }
  }
  return true;
}

export const buscarEntesPorTermo = cache(
  async (termoBruto: string): Promise<ResultadoBuscaEntes> => {
    const termo = termoBruto.trim();
    if (!termoBuscaValido(termo)) return { estado: "termo_invalido" };
    const base = baseDaApi();
    if (base === null) return { estado: "nao_configurada" };

    const prazoFinal = Date.now() + PRAZO_BUSCA_MS;
    const primeira = await buscarPaginaLista(base, 1, prazoFinal);
    if (primeira === null) return { estado: "indisponivel" };

    const paginas: PaginaLista[] = [primeira];
    for (
      let inicio = 2;
      inicio <= TOTAL_PAGINAS_LISTA;
      inicio += PAGINAS_EM_PARALELO
    ) {
      const numeros = Array.from(
        {
          length: Math.min(
            PAGINAS_EM_PARALELO,
            TOTAL_PAGINAS_LISTA - inicio + 1,
          ),
        },
        (_, indice) => inicio + indice,
      );
      const lote = await Promise.all(
        numeros.map((numero) => buscarPaginaLista(base, numero, prazoFinal)),
      );
      for (const pagina of lote) {
        if (pagina === null) return { estado: "indisponivel" };
        paginas.push(pagina);
      }
    }

    // Proveniência e cobertura idênticas em todas as páginas, a busca
    // não mistura coletas nem coberturas diferentes.
    const referencia = JSON.stringify({
      p: primeira.proveniencia,
      c: primeira.cobertura,
    });
    for (const pagina of paginas) {
      if (
        JSON.stringify({ p: pagina.proveniencia, c: pagina.cobertura }) !==
        referencia
      ) {
        return { estado: "indisponivel" };
      }
    }

    const itens = paginas.flatMap((pagina) => pagina.itens);
    if (!conjuntoListaValido(itens)) return { estado: "indisponivel" };

    const termoNormalizado = normalizarTextoBusca(termo);
    const ehCodigo = /^\d{2}$/.test(termo) || /^\d{7}$/.test(termo);
    const correspondentes = itens.filter((item) =>
      ehCodigo
        ? item.resumo.ibge_code === termo
        : normalizarTextoBusca(item.resumo.official_name).includes(
            termoNormalizado,
          ),
    );

    // Exclusão nomeada correspondente ao termo é dita como exclusão,
    // nunca como resultado nem como ausência silenciosa. Brasília não
    // é município e o ente distrital é o Distrito Federal.
    const excluidoCorrespondente =
      primeira.cobertura.excluded.find(
        (excluido) =>
          excluido.ibge_code === termo ||
          (!ehCodigo &&
            normalizarTextoBusca(excluido.name).includes(termoNormalizado)),
      ) ?? null;

    const resultados = correspondentes
      .slice(0, LIMITE_RESULTADOS_BUSCA)
      .map((item) => {
        const codigo = item.resumo.ibge_code;
        const siglaUf =
          codigo === null
            ? null
            : (UF_POR_CODIGO[codigo.slice(0, 2)]?.sigla ?? null);
        return { ...item.resumo, sigla_uf: siglaUf };
      });

    return {
      estado: "ok",
      resultados,
      totalResultados: correspondentes.length,
      excluidoCorrespondente,
      proveniencia: primeira.proveniencia,
      cobertura: primeira.cobertura,
    };
  },
);
