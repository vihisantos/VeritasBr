const SOURCE = "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?intrarregiao=municipio&qualidade=minima&formato=application/vnd.geo%2Bjson";
const REFERENCE_SOURCE = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios";

// Universo de referência da cobertura: o cadastro de municípios da API de
// Localidades. É dado complementar: se esta consulta falhar, a cobertura é
// divulgada como não verificada e o dado principal continua publicado.
async function fetchReferenceMunicipalities() {
  const upstream = await fetch(REFERENCE_SOURCE, { signal: AbortSignal.timeout(8000) });
  if (!upstream.ok) throw new Error("IBGE Localidades respondeu HTTP " + upstream.status);
  const rows = await upstream.json();
  if (!Array.isArray(rows)) throw new Error("Formato inesperado no cadastro de referência.");

  const reference = new Map();
  for (const city of rows) {
    const code = String(city?.id ?? "");
    // Código inválido ou duplicado tornaria o universo de referência menor
    // ou ambíguo em silêncio: a referência inteira é tratada como não
    // verificável em vez de medir cobertura sobre um universo reduzido.
    if (!/^\d{7}$/.test(code)) throw new Error("Cadastro de referência com código inválido.");
    if (reference.has(code)) throw new Error("Cadastro de referência com código duplicado.");
    const uf = city.microrregiao?.mesorregiao?.UF
      || city["regiao-imediata"]?.["regiao-intermediaria"]?.UF;
    // Código válido sem nome continua no universo de referência, com nome
    // nulo: descartá-lo poderia declarar complete faltando um município.
    const name = typeof city.nome === "string" && city.nome.trim() ? city.nome.trim() : null;
    reference.set(code, { code, name, state: uf?.sigla || null });
  }
  if (reference.size < 5000) throw new Error("Cadastro de referência incompleto.");
  return reference;
}

function buildCoverage(returnedCodes, referenceResult, limitation) {
  // returnedCount conta itens retornados, inclusive duplicados; ausência e
  // inesperado são calculados por conjunto de códigos, e a duplicidade é
  // divulgada à parte, inclusive quando a referência não pôde ser verificada.
  // Decisão registrada: com referência independente, duplicado sozinho não
  // rebaixa o status, porque não mascara ausência, que é calculada por
  // conjunto, e complete não afirma unicidade. Duplicado acompanhado de
  // ausente continua partial pelo ausente. É diferente do endpoint do
  // próprio cadastro, sem referência independente, onde duplicado rebaixa.
  const returnedCounts = new Map();
  for (const code of returnedCodes) {
    returnedCounts.set(code, (returnedCounts.get(code) || 0) + 1);
  }
  const duplicateCodes = [...returnedCounts.entries()]
    .filter(([, count]) => count > 1)
    .map(([code]) => code)
    .sort();
  const base = {
    referenceUniverse: "cadastro de municípios da API de Localidades do IBGE",
    referenceSource: "IBGE — API de Localidades",
    referenceSourceUrl: REFERENCE_SOURCE,
    returnedCount: returnedCodes.length,
    duplicateCount: returnedCodes.length - returnedCounts.size,
    duplicateCodes
  };
  if (referenceResult.status !== "fulfilled") {
    return {
      status: "unverified",
      ...base,
      referenceCount: null,
      missingCount: null,
      missingCodes: null,
      missingMunicipalities: null,
      unexpectedCount: null,
      unexpectedCodes: null,
      limitation: "Não foi possível consultar o cadastro de referência nesta coleta, "
        + "então a cobertura em relação a ele não foi verificada e não deve ser lida "
        + "como completa. " + limitation
    };
  }
  const reference = referenceResult.value;
  const returned = new Set(returnedCodes);
  const missingMunicipalities = [...reference.values()]
    .filter(municipality => !returned.has(municipality.code));
  const unexpectedCodes = [...returned].filter(code => !reference.has(code)).sort();
  return {
    status: missingMunicipalities.length ? "partial" : "complete",
    ...base,
    referenceCount: reference.size,
    missingCount: missingMunicipalities.length,
    missingCodes: missingMunicipalities.map(municipality => municipality.code),
    missingMunicipalities,
    unexpectedCount: unexpectedCodes.length,
    unexpectedCodes,
    limitation
  };
}

// Feição sem geometria não cobre município nenhum: geometry ausente, nula,
// sem tipo ou sem coordenadas (e, em GeometryCollection, sem geometries)
// não é publicada nem entra na conta de cobertura, então o município
// aparece como ausente e a cobertura não fecha complete por ele. A
// checagem é só de presença, não valida a topologia das coordenadas.
function hasGeometry(feature) {
  const geometry = feature?.geometry;
  if (!geometry || typeof geometry !== "object") return false;
  if (typeof geometry.type !== "string" || !geometry.type.trim()) return false;
  if (Array.isArray(geometry.coordinates)) return geometry.coordinates.length > 0;
  if (Array.isArray(geometry.geometries)) return geometry.geometries.length > 0;
  return false;
}

// Fonte principal encapsulada, incluindo o consumo do corpo: a promessa
// entra no allSettled junto da referência complementar, então os dois corpos
// são consumidos em paralelo e lentidão da referência não deixa o corpo
// principal parado consumindo o próprio timeout.
async function fetchMeshPayload() {
  const upstream = await fetch(SOURCE, { signal: AbortSignal.timeout(15000) });
  if (!upstream.ok) throw new Error("IBGE respondeu HTTP " + upstream.status);
  const payload = await upstream.json();
  if (payload?.type !== "FeatureCollection" || !Array.isArray(payload.features)) {
    throw new Error("Formato GeoJSON inesperado.");
  }
  return payload;
}

module.exports = async function handler(req, res) {
  if (req.method !== "GET") {
    res.setHeader("Allow", "GET");
    res.setHeader("Cache-Control", "no-store");
    return res.status(405).json({ error: "Método não permitido." });
  }

  try {
    const [payloadResult, referenceResult] = await Promise.allSettled([
      fetchMeshPayload(),
      fetchReferenceMunicipalities()
    ]);
    if (payloadResult.status !== "fulfilled") throw payloadResult.reason;
    const payload = payloadResult.value;

    const features = payload.features.map(feature => {
      if (!hasGeometry(feature)) return null;
      const props = feature.properties || {};
      // Tenta os campos alternativos quando o primeiro existe mas não
      // valida, em vez de descartar a feição de imediato.
      let code = "";
      for (const raw of [props.codarea, props.CD_MUN, props.CD_MUNICIPIO, feature.id]) {
        if (raw === null || raw === undefined || raw === "") continue;
        const candidate = String(raw).replace(/\D/g, "");
        if (/^\d{7}$/.test(candidate)) { code = candidate; break; }
      }
      if (!code) return null;
      return { ...feature, properties: { ...props, veritas_code: code } };
    }).filter(Boolean);

    if (features.length < 5000) throw new Error("Cobertura municipal incompleta: " + features.length + " feições válidas.");

    const coverage = buildCoverage(
      features.map(feature => feature.properties.veritas_code),
      referenceResult,
      "Cobertura medida contra o cadastro de municípios da API de Localidades "
      + "do IBGE no momento da coleta. Município do cadastro ausente na malha, "
      + "inclusive quando a feição dele vem sem geometria, não tem geometria "
      + "publicada neste endpoint e não conta como coberto, e nenhuma "
      + "geometria é "
      + "estimada ou preenchida. A causa de uma ausência na fonte oficial "
      + "não é afirmada aqui. O status mede ausência em relação ao cadastro: "
      + "código retornado fora do cadastro é divulgado em unexpectedCodes e, "
      + "sozinho, não muda o status, então complete não afirma igualdade "
      + "exata entre os conjuntos. Código duplicado na malha é divulgado em "
      + "duplicateCodes e, sozinho, também não muda o status, porque a "
      + "ausência é calculada por conjunto de códigos e o duplicado não a "
      + "mascara; duplicado acompanhado de ausente continua partial pelo "
      + "ausente nomeado. As feições repetidas continuam publicadas como "
      + "retornadas pela fonte, sem escolha nem fusão entre elas, então "
      + "complete não afirma unicidade e a contagem de feições não deve ser "
      + "lida como contagem de municípios únicos."
    );
    // Cobertura não verificada por falha transitória da referência não fica
    // em cache pelo prazo longo das respostas verificadas.
    res.setHeader("Cache-Control", coverage.status === "unverified"
      ? "public, s-maxage=300, stale-while-revalidate=600"
      : "public, s-maxage=86400, stale-while-revalidate=604800");
    return res.status(200).json({
      data: { type: "FeatureCollection", features },
      metadata: {
        source: "IBGE — API de Malhas",
        sourceUrl: SOURCE,
        territorialLevel: "municípios",
        identifier: "código IBGE de sete dígitos",
        featureCount: features.length,
        coverage,
        retrievedAt: new Date().toISOString()
      }
    });
  } catch (error) {
    console.error("VERITAS municipal mesh:", error);
    res.setHeader("Cache-Control", "no-store");
    return res.status(502).json({ error: "Não foi possível obter a malha municipal oficial.", source: "IBGE" });
  }
};
