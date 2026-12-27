const SOURCE = "https://apisidra.ibge.gov.br/values/t/4709/n6/all/v/93/p/2022";

function parseValue(raw) {
  const value = String(raw ?? "").trim();
  if (!value || value === "..." || value === "-" || value === "X") return null;
  const parsed = Number(value.replace(/\./g, "").replace(",", "."));
  return Number.isFinite(parsed) ? parsed : null;
}

module.exports = async function handler(req, res) {
  if (req.method !== "GET") {
    res.setHeader("Allow", "GET");
    res.setHeader("Cache-Control", "no-store");
    return res.status(405).json({ error: "Método não permitido." });
  }
  const year = String(req.query?.year || "2022");
  if (year !== "2022") {
    res.setHeader("Cache-Control", "no-store");
    return res.status(400).json({ error: "Nesta versão, somente o Censo Demográfico 2022 está disponível.", supportedYears: [2022] });
  }

  try {
    const upstream = await fetch(SOURCE, { signal: AbortSignal.timeout(15000) });
    if (!upstream.ok) throw new Error("SIDRA respondeu HTTP " + upstream.status);
    const rows = await upstream.json();
    if (!Array.isArray(rows) || rows.length < 2) throw new Error("Resposta SIDRA vazia ou inválida.");

    const records = rows.slice(1).map(row => ({
      municipalityCode: String(row.D1C || "").replace(/\D/g, ""),
      value: parseValue(row.V)
    })).filter(row => /^\d{7}$/.test(row.municipalityCode) && row.value !== null);

    if (records.length < 5000) throw new Error("Cobertura de população municipal incompleta: " + records.length + " registros válidos.");

    res.setHeader("Cache-Control", "public, s-maxage=86400, stale-while-revalidate=604800");
    return res.status(200).json({
      data: records,
      metadata: {
        source: "IBGE — SIDRA, tabela 4709, variável 93",
        sourceUrl: SOURCE,
        table: "4709",
        variable: "93 — população residente",
        year: 2022,
        referenceDate: "2022-08-01",
        territorialLevel: "municípios (N6)",
        identifier: "código IBGE de sete dígitos",
        unit: "habitantes",
        recordCount: records.length,
        retrievedAt: new Date().toISOString()
      }
    });
  } catch (error) {
    console.error("VERITAS Census population:", error);
    res.setHeader("Cache-Control", "no-store");
    return res.status(502).json({ error: "Não foi possível obter a população do Censo 2022.", source: "IBGE/SIDRA" });
  }
};
