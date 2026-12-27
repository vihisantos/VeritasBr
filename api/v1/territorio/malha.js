const SOURCE = "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?intrarregiao=municipio&qualidade=minima&formato=application/vnd.geo%2Bjson";

module.exports = async function handler(req, res) {
  if (req.method !== "GET") {
    res.setHeader("Allow", "GET");
    res.setHeader("Cache-Control", "no-store");
    return res.status(405).json({ error: "Método não permitido." });
  }

  try {
    const upstream = await fetch(SOURCE, { signal: AbortSignal.timeout(15000) });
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
        retrievedAt: new Date().toISOString()
      }
    });
  } catch (error) {
    console.error("VERITAS municipal mesh:", error);
    res.setHeader("Cache-Control", "no-store");
    return res.status(502).json({ error: "Não foi possível obter a malha municipal oficial.", source: "IBGE" });
  }
};
