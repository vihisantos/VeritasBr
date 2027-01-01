// Testes de api/v1/indicadores/populacao.js (população do Censo 2022).
// Critério 11 da issue #19: códigos, ausência de dados, respostas inválidas
// e falhas de API, incluindo a falha da fonte complementar de referência.
// Fontes oficiais são sempre simuladas, nenhum dado real.

const { describe, test } = require("node:test");
const assert = require("node:assert/strict");

const handler = require("../api/v1/indicadores/populacao.js");
const {
  CACHE_LONGO,
  CACHE_CURTO,
  codigosSinteticos,
  linhasDeReferencia,
  respostaJson,
  respostaErroHttp,
  respostaJsonMalformado,
  comFetch,
  invocar
} = require("./helpers.js");

// Linhas no formato do SIDRA: primeira linha é o cabeçalho, D1C é o código
// do município e V é o valor publicado.
function linhasSidra(codigos, valor = "1000") {
  return [
    { D1C: "Município (Código)", V: "Valor" },
    ...codigos.map((code) => ({ D1C: code, V: valor }))
  ];
}

// Roteia o fetch falso: SIDRA é a fonte principal, localidades é a
// referência complementar. Cada lado pode ser trocado por um cenário.
function roteador({ sidra, referencia }) {
  return (url) => {
    if (url.includes("apisidra")) return sidra();
    if (url.includes("/localidades/")) return referencia();
    throw new Error(`URL inesperada no teste: ${url}`);
  };
}

describe("GET /api/v1/indicadores/populacao", { concurrency: false }, () => {
  test("método diferente de GET retorna 405 com Allow e sem cache", async (t) => {
    const chamadas = comFetch(t, () => {
      throw new Error("fetch não deveria ser chamado");
    });
    const res = await invocar(handler, { method: "POST", query: {} });
    assert.equal(res.statusCode, 405);
    assert.equal(res.headers.Allow, "GET");
    assert.equal(res.headers["Cache-Control"], "no-store");
    assert.equal(chamadas.length, 0);
  });

  test("ano diferente de 2022 retorna 400 com os anos suportados", async (t) => {
    const chamadas = comFetch(t, () => {
      throw new Error("fetch não deveria ser chamado");
    });
    const res = await invocar(handler, { method: "GET", query: { year: "2020" } });
    assert.equal(res.statusCode, 400);
    assert.equal(res.headers["Cache-Control"], "no-store");
    assert.deepEqual(res.body.supportedYears, [2022]);
    assert.equal(chamadas.length, 0);
  });

  test("sucesso publica códigos de sete dígitos e cobertura complete", async (t) => {
    const codigos = codigosSinteticos(5001);
    const linhas = linhasSidra(codigos);
    // Valor com separador de milhar no formato da fonte.
    linhas[1] = { D1C: codigos[0], V: "1.234" };
    comFetch(t, roteador({
      sidra: () => respostaJson(linhas),
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handler, { method: "GET", query: { year: "2022" } });
    assert.equal(res.statusCode, 200);
    assert.equal(res.headers["Cache-Control"], CACHE_LONGO);
    assert.equal(res.body.metadata.recordCount, 5001);
    assert.equal(res.body.metadata.year, 2022);
    assert.equal(res.body.metadata.referenceDate, "2022-08-01");
    for (const registro of res.body.data) {
      assert.match(registro.municipalityCode, /^\d{7}$/);
      assert.equal(typeof registro.value, "number");
    }
    assert.equal(res.body.data[0].value, 1234);
    const coverage = res.body.metadata.coverage;
    assert.equal(coverage.status, "complete");
    assert.equal(coverage.referenceCount, 5001);
    assert.equal(coverage.missingCount, 0);
    assert.deepEqual(coverage.missingCodes, []);
  });

  test("ausência e valor não publicado viram partial nomeado, sem estimativa", async (t) => {
    const codigos = codigosSinteticos(5001);
    const linhas = linhasSidra(codigos);
    // Município presente na tabela mas sem valor publicado ("...").
    linhas[1] = { D1C: codigos[0], V: "..." };
    // E um município do cadastro que nem aparece na tabela.
    const referencia = [...codigos, "2000001"];
    comFetch(t, roteador({
      sidra: () => respostaJson(linhas),
      referencia: () => respostaJson(linhasDeReferencia(referencia))
    }));
    const res = await invocar(handler, { method: "GET", query: {} });
    assert.equal(res.statusCode, 200);
    const coverage = res.body.metadata.coverage;
    assert.equal(coverage.status, "partial");
    assert.equal(coverage.referenceCount, 5002);
    assert.equal(coverage.returnedCount, 5000);
    assert.equal(coverage.missingCount, 2);
    assert.deepEqual(
      [...coverage.missingCodes].sort(),
      [codigos[0], "2000001"].sort()
    );
    // Nenhum valor é estimado ou preenchido para os ausentes.
    assert.ok(!res.body.data.some((r) => r.municipalityCode === codigos[0]));
    assert.ok(!res.body.data.some((r) => r.municipalityCode === "2000001"));
  });

  test("código inválido e valor inválido são descartados, duplicado é divulgado", async (t) => {
    const codigos = codigosSinteticos(5001);
    const linhas = linhasSidra(codigos);
    linhas.push({ D1C: "123", V: "1000" });
    linhas.push({ D1C: "2999998", V: "não é número" });
    linhas.push({ D1C: codigos[0], V: "1000" });
    comFetch(t, roteador({
      sidra: () => respostaJson(linhas),
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handler, { method: "GET", query: {} });
    assert.equal(res.statusCode, 200);
    assert.equal(res.body.metadata.recordCount, 5002);
    assert.ok(!res.body.data.some((r) => r.municipalityCode === "123"));
    assert.ok(!res.body.data.some((r) => r.municipalityCode === "2999998"));
    const coverage = res.body.metadata.coverage;
    assert.equal(coverage.duplicateCount, 1);
    assert.deepEqual(coverage.duplicateCodes, [codigos[0]]);
    assert.equal(coverage.missingCount, 0);
    // Decisão registrada: duplicado sozinho, com referência independente,
    // não rebaixa o status, porque não mascara ausência, e complete não
    // afirma unicidade. Os registros repetidos saem como a fonte retornou.
    assert.equal(coverage.status, "complete");
    assert.equal(
      res.body.data.filter((r) => r.municipalityCode === codigos[0]).length,
      2
    );
    assert.match(coverage.limitation, /duplicateCodes/);
    assert.match(coverage.limitation, /complete não afirma unicidade/);
  });

  test("duplicado acompanhado de ausente continua partial pelo ausente", async (t) => {
    const codigos = codigosSinteticos(5001);
    const linhas = linhasSidra(codigos);
    linhas.push({ D1C: codigos[0], V: "1000" });
    const referencia = [...codigos, "2000001"];
    comFetch(t, roteador({
      sidra: () => respostaJson(linhas),
      referencia: () => respostaJson(linhasDeReferencia(referencia))
    }));
    const res = await invocar(handler, { method: "GET", query: {} });
    assert.equal(res.statusCode, 200);
    const coverage = res.body.metadata.coverage;
    // O duplicado não mascara a ausência: nunca complete com ausente.
    assert.equal(coverage.status, "partial");
    assert.equal(coverage.returnedCount, 5002);
    assert.equal(coverage.duplicateCount, 1);
    assert.deepEqual(coverage.duplicateCodes, [codigos[0]]);
    assert.equal(coverage.missingCount, 1);
    assert.deepEqual(coverage.missingCodes, ["2000001"]);
  });

  test("valor negativo ou fracionário não é publicado e vira ausência nomeada", async (t) => {
    const codigos = codigosSinteticos(5006);
    const linhas = linhasSidra(codigos);
    // Contagem de habitantes não admite negativo nem fração, em nenhuma
    // das grafias da fonte: nenhum destes sai publicado.
    const invalidos = ["-5", "-1.234", "-0", "10,5", "1.234,5"];
    invalidos.forEach((valor, i) => {
      linhas[i + 1] = { D1C: codigos[i], V: valor };
    });
    // Zero é contagem válida e decimal zerado continua inteiro.
    linhas[invalidos.length + 1] = { D1C: codigos[invalidos.length], V: "0" };
    linhas[invalidos.length + 2] = { D1C: codigos[invalidos.length + 1], V: "1.000,00" };
    comFetch(t, roteador({
      sidra: () => respostaJson(linhas),
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handler, { method: "GET", query: {} });
    assert.equal(res.statusCode, 200);
    assert.equal(res.body.metadata.recordCount, 5001);
    for (const registro of res.body.data) {
      assert.ok(Number.isInteger(registro.value));
      assert.ok(registro.value >= 0);
      assert.ok(!Object.is(registro.value, -0));
    }
    const porCodigo = new Map(res.body.data.map((r) => [r.municipalityCode, r.value]));
    assert.equal(porCodigo.get(codigos[invalidos.length]), 0);
    assert.equal(porCodigo.get(codigos[invalidos.length + 1]), 1000);
    const coverage = res.body.metadata.coverage;
    // Cobertura parcial nunca sai como complete: os inválidos são
    // nomeados como ausentes, sem valor estimado ou preenchido.
    assert.equal(coverage.status, "partial");
    assert.equal(coverage.returnedCount, 5001);
    assert.equal(coverage.missingCount, invalidos.length);
    assert.deepEqual(
      [...coverage.missingCodes].sort(),
      codigos.slice(0, invalidos.length).sort()
    );
    for (const codigo of codigos.slice(0, invalidos.length)) {
      assert.ok(!porCodigo.has(codigo));
    }
  });

  test("falha da referência rebaixa para unverified e mantém a população", async (t) => {
    const codigos = codigosSinteticos(5001);
    comFetch(t, roteador({
      sidra: () => respostaJson(linhasSidra(codigos)),
      referencia: () => respostaErroHttp(503)
    }));
    const res = await invocar(handler, { method: "GET", query: {} });
    assert.equal(res.statusCode, 200);
    // Cobertura não verificada não fica no cache longo.
    assert.equal(res.headers["Cache-Control"], CACHE_CURTO);
    assert.equal(res.body.metadata.recordCount, 5001);
    const coverage = res.body.metadata.coverage;
    assert.equal(coverage.status, "unverified");
    assert.equal(coverage.referenceCount, null);
    assert.equal(coverage.missingCount, null);
    assert.equal(coverage.missingCodes, null);
    assert.equal(coverage.returnedCount, 5001);
  });

  test("referência com código inválido é tratada como não verificável", async (t) => {
    const codigos = codigosSinteticos(5001);
    const linhas = linhasDeReferencia(codigos);
    linhas.push({ id: 123, nome: "Código Curto" });
    comFetch(t, roteador({
      sidra: () => respostaJson(linhasSidra(codigos)),
      referencia: () => respostaJson(linhas)
    }));
    const res = await invocar(handler, { method: "GET", query: {} });
    assert.equal(res.statusCode, 200);
    assert.equal(res.headers["Cache-Control"], CACHE_CURTO);
    assert.equal(res.body.metadata.coverage.status, "unverified");
    assert.equal(res.body.metadata.recordCount, 5001);
  });

  test("erro HTTP da fonte principal vira 502 controlado, sem cache", async (t) => {
    const codigos = codigosSinteticos(5001);
    comFetch(t, roteador({
      sidra: () => respostaErroHttp(500),
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handler, { method: "GET", query: {} });
    assert.equal(res.statusCode, 502);
    assert.equal(res.headers["Cache-Control"], "no-store");
    assert.equal(res.body.source, "IBGE/SIDRA");
  });

  test("JSON malformado da fonte principal vira 502 controlado", async (t) => {
    const codigos = codigosSinteticos(5001);
    comFetch(t, roteador({
      sidra: () => respostaJsonMalformado(),
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handler, { method: "GET", query: {} });
    assert.equal(res.statusCode, 502);
    assert.equal(res.headers["Cache-Control"], "no-store");
  });

  test("resposta vazia ou em formato inesperado vira 502 controlado", async (t) => {
    const codigos = codigosSinteticos(5001);
    for (const payload of [{ nao: "é lista" }, [], [{ D1C: "cabeçalho" }]]) {
      comFetch(t, roteador({
        sidra: () => respostaJson(payload),
        referencia: () => respostaJson(linhasDeReferencia(codigos))
      }));
      const res = await invocar(handler, { method: "GET", query: {} });
      assert.equal(res.statusCode, 502);
      assert.equal(res.headers["Cache-Control"], "no-store");
    }
  });

  test("falha de rede na fonte principal vira 502 controlado", async (t) => {
    const codigos = codigosSinteticos(5001);
    comFetch(t, roteador({
      sidra: () => {
        throw new TypeError("fetch failed");
      },
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handler, { method: "GET", query: {} });
    assert.equal(res.statusCode, 502);
    assert.equal(res.headers["Cache-Control"], "no-store");
  });

  test("registros válidos insuficientes não são publicados", async (t) => {
    const codigos = codigosSinteticos(5001);
    comFetch(t, roteador({
      sidra: () => respostaJson(linhasSidra(codigosSinteticos(10))),
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handler, { method: "GET", query: {} });
    assert.equal(res.statusCode, 502);
    assert.equal(res.headers["Cache-Control"], "no-store");
  });
});
