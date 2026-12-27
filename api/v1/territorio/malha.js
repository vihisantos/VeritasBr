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
    const code = String(city.id);
    if (!/^\d{7}$/.test(code) || !city.nome) continue;
    const uf = city.microrregiao?.mesorregiao?.UF
      || city["regiao-imediata"]?.["regiao-intermediaria"]?.UF;
    reference.set(code, { code, name: city.nome, state: uf?.sigla || null });
  }
  if (reference.size < 5000) throw new Error("Cadastro de referência incompleto.");
  return reference;
}

function buildCoverage(returnedCodes, referenceResult, limitation) {
  const base = {
    referenceUniverse: "cadastro de municípios da API de Localidades do IBGE",
    referenceSource: "IBGE — API de Localidades",
    referenceSourceUrl: REFERENCE_SOURCE,
    returnedCount: returnedCodes.length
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

module.exports = async function handler(req, res) {
  if (req.method !== "GET") {
    res.setHeader("Allow", "GET");
    res.setHeader("Cache-Control", "no-store");
    return res.status(405).json({ error: "Método não permitido." });
  }

  try {
    const [upstreamResult, referenceResult] = await Promise.allSettled([
      fetch(SOURCE, { signal: AbortSignal.timeout(15000) }),
      fetchReferenceMunicipalities()
    ]);
    if (upstreamResult.status !== "fulfilled") throw upstreamResult.reason;
    const upstream = upstreamResult.value;
    if (!upstream.ok) throw new Error("IBGE respondeu HTTP " + upstream.status);
    const payload = await upstream.json();
    if (payload?.type !== "FeatureCollection" || !Array.isArray(payload.features)) {
      throw new Error("Formato GeoJSON inesperado.");
    }

    const features = payload.features.map(feature => {
      const props = feature.properties || {};
      const raw = props.codarea ?? props.CD_MUN ?? props.CD_MUNICIPIO ?? feature.id ?? "";
      const code = String(raw).replace(/\D/g, "");
      if (!/^\d{7}$/.test(code)) return null;
      return { ...feature, properties: { ...props, veritas_code: code } };
    }).filter(Boolean);

    if (features.length < 5000) throw new Error("Cobertura municipal incompleta: " + features.length + " feições válidas.");

    res.setHeader("Cache-Control", "public, s-maxage=86400, stale-while-revalidate=604800");
    return res.status(200).json({
      data: { type: "FeatureCollection", features },
      metadata: {
        source: "IBGE — API de Malhas",
        sourceUrl: SOURCE,
        territorialLevel: "municípios",
        identifier: "código IBGE de sete dígitos",
        featureCount: features.length,
        coverage: buildCoverage(
          features.map(feature => feature.properties.veritas_code),
          referenceResult,
          "Cobertura medida contra o cadastro de municípios da API de Localidades "
          + "do IBGE no momento da coleta. Município do cadastro ausente na malha "
          + "não tem geometria publicada neste endpoint, e nenhuma geometria é "
          + "estimada ou preenchida. A causa de uma ausência na fonte oficial "
          + "não é afirmada aqui."
        ),
        retrievedAt: new Date().toISOString()
      }
    });
  } catch (error) {
    console.error("VERITAS municipal mesh:", error);
    res.setHeader("Cache-Control", "no-store");
    return res.status(502).json({ error: "Não foi possível obter a malha municipal oficial.", source: "IBGE" });
  }
};
