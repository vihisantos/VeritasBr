const SOURCE = "https://apisidra.ibge.gov.br/values/t/4709/n6/all/v/93/p/2022";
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
    const [upstreamResult, referenceResult] = await Promise.allSettled([
      fetch(SOURCE, { signal: AbortSignal.timeout(15000) }),
      fetchReferenceMunicipalities()
    ]);
    if (upstreamResult.status !== "fulfilled") throw upstreamResult.reason;
    const upstream = upstreamResult.value;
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
        coverage: buildCoverage(
          records.map(record => record.municipalityCode),
          referenceResult,
          "Cobertura medida contra o cadastro de municípios da API de Localidades "
          + "do IBGE no momento da coleta. Município do cadastro ausente nesta "
          + "tabela não tem população do Censo 2022 publicada neste endpoint, e "
          + "nenhum valor é estimado ou preenchido. A causa de uma ausência na "
          + "fonte oficial não é afirmada aqui."
        ),
        retrievedAt: new Date().toISOString()
      }
    });
  } catch (error) {
    console.error("VERITAS Census population:", error);
    res.setHeader("Cache-Control", "no-store");
    return res.status(502).json({ error: "Não foi possível obter a população do Censo 2022.", source: "IBGE/SIDRA" });
  }
};
