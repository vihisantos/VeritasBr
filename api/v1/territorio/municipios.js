const SOURCE = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios";

module.exports = async function handler(req, res) {
  if (req.method !== "GET") {
    res.setHeader("Allow", "GET");
    res.setHeader("Cache-Control", "no-store");
    return res.status(405).json({ error: "Método não permitido." });
  }

  try {
    const upstream = await fetch(SOURCE, { signal: AbortSignal.timeout(12000) });
    if (!upstream.ok) throw new Error("IBGE respondeu HTTP " + upstream.status);
    const rows = await upstream.json();
    if (!Array.isArray(rows)) throw new Error("Formato inesperado no cadastro de localidades.");

    const municipalities = rows.map(city => {
      const uf = city.microrregiao?.mesorregiao?.UF
        || city["regiao-imediata"]?.["regiao-intermediaria"]?.UF;
      return {
        code: String(city.id),
        name: city.nome,
        state: uf?.sigla || null,
        stateName: uf?.nome || null
      };
    }).filter(city => /^\d{7}$/.test(city.code) && city.name);

    if (municipalities.length < 5000) throw new Error("Cadastro municipal incompleto.");

    res.setHeader("Cache-Control", "public, s-maxage=86400, stale-while-revalidate=604800");
    return res.status(200).json({
      data: municipalities,
      metadata: {
        source: "IBGE — API de Localidades",
        sourceUrl: SOURCE,
        territorialLevel: "municípios",
        identifier: "código IBGE de sete dígitos",
        recordCount: municipalities.length,
        retrievedAt: new Date().toISOString()
      }
    });
  } catch (error) {
    console.error("VERITAS municipalities:", error);
    res.setHeader("Cache-Control", "no-store");
    return res.status(502).json({ error: "Não foi possível obter o cadastro municipal oficial.", source: "IBGE" });
  }
};
