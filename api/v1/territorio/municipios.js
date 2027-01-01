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
      // Mesmo trim do cadastro de referência dos demais endpoints: nome
      // só de espaços, ou que não é texto, vira nulo e não sai publicado
      // em branco; nome válido sai sem os espaços das bordas.
      const name = typeof city.nome === "string" && city.nome.trim() ? city.nome.trim() : null;
      return {
        code: String(city.id),
        name,
        state: uf?.sigla || null,
        stateName: uf?.nome || null
      };
    }).filter(city => /^\d{7}$/.test(city.code) && city.name);

    if (municipalities.length < 5000) throw new Error("Cadastro municipal incompleto.");

    // Este endpoint é o próprio universo de referência dos demais. A cobertura
    // aqui é medida contra a resposta da fonte: linhas descartadas por código
    // ou nome inválidos contam como ausentes, mesmo quando o código não pode
    // ser listado. Presença no cadastro não garante geometria nem população.
    const missingMunicipalities = rows
      .map(city => {
        const uf = city.microrregiao?.mesorregiao?.UF
          || city["regiao-imediata"]?.["regiao-intermediaria"]?.UF;
        // A mesma normalização da publicação: nome só de espaços conta
        // como ausente aqui também, com nome nulo, e rebaixa a cobertura.
        const name = typeof city.nome === "string" && city.nome.trim() ? city.nome.trim() : null;
        return { code: String(city.id), name, state: uf?.sigla || null };
      })
      .filter(city => !/^\d{7}$/.test(city.code) || !city.name);
    // Duplicidade também rebaixa a cobertura: com um código repetido, o
    // total de códigos únicos retornados fica abaixo do total de linhas da
    // resposta, mesmo sem linha descartada, e o município eventualmente
    // ausente não pode ser identificado a partir da própria resposta.
    const returnedCounts = new Map();
    for (const city of municipalities) {
      returnedCounts.set(city.code, (returnedCounts.get(city.code) || 0) + 1);
    }
    const duplicateCodes = [...returnedCounts.entries()]
      .filter(([, count]) => count > 1)
      .map(([code]) => code)
      .sort();
    const missingCount = rows.length - returnedCounts.size;
    const coverage = {
      status: missingCount > 0 ? "partial" : "complete",
      referenceUniverse: "cadastro de municípios da API de Localidades do IBGE (resposta da fonte)",
      referenceSource: "IBGE — API de Localidades",
      referenceSourceUrl: SOURCE,
      returnedCount: municipalities.length,
      duplicateCount: municipalities.length - returnedCounts.size,
      duplicateCodes,
      referenceCount: rows.length,
      missingCount,
      missingCodes: missingMunicipalities
        .map(city => city.code)
        .filter(code => /^\d{7}$/.test(code)),
      missingMunicipalities,
      unexpectedCount: 0,
      unexpectedCodes: [],
      limitation: "Cobertura medida contra a própria resposta do cadastro de "
        + "municípios da API de Localidades do IBGE no momento da coleta; a "
        + "completude desse cadastro em relação ao universo real de municípios "
        + "não é verificada de forma independente neste endpoint. Presença no "
        + "cadastro não garante geometria nem população nos conjuntos "
        + "complementares: a cobertura de cada um é divulgada em "
        + "metadata.coverage dos endpoints de malha e de população, e nenhum "
        + "valor ausente é estimado ou preenchido. Código duplicado na "
        + "resposta da fonte é divulgado em duplicateCodes e rebaixa a "
        + "cobertura para partial, porque os códigos únicos retornados ficam "
        + "abaixo do total de linhas, sem que o município eventualmente "
        + "ausente possa ser identificado a partir da resposta."
    };

    res.setHeader("Cache-Control", "public, s-maxage=86400, stale-while-revalidate=604800");
    return res.status(200).json({
      data: municipalities,
      metadata: {
        source: "IBGE — API de Localidades",
        sourceUrl: SOURCE,
        territorialLevel: "municípios",
        identifier: "código IBGE de sete dígitos",
        recordCount: municipalities.length,
        coverage,
        retrievedAt: new Date().toISOString()
      }
    });
  } catch (error) {
    console.error("VERITAS municipalities:", error);
    res.setHeader("Cache-Control", "no-store");
    return res.status(502).json({ error: "Não foi possível obter o cadastro municipal oficial.", source: "IBGE" });
  }
};
