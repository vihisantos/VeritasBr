// Testes de api/v1/territorio/municipios.js (cadastro de municípios).
// Critério 11 da issue #19: códigos, ausência de dados, respostas inválidas
// e falhas de API. Fonte oficial é sempre simulada, nenhum dado real.

const { describe, test } = require("node:test");
const assert = require("node:assert/strict");

const handler = require("../api/v1/territorio/municipios.js");
const {
  CACHE_LONGO,
  codigosSinteticos,
  linhasDeReferencia,
  respostaJson,
  respostaErroHttp,
  respostaJsonMalformado,
  comFetch,
  invocar
} = require("./helpers.js");

describe("GET /api/v1/territorio/municipios", { concurrency: false }, () => {
  test("método diferente de GET retorna 405 com Allow e sem cache", async (t) => {
    const chamadas = comFetch(t, () => {
      throw new Error("fetch não deveria ser chamado");
    });
    const res = await invocar(handler, { method: "POST" });
    assert.equal(res.statusCode, 405);
    assert.equal(res.headers.Allow, "GET");
    assert.equal(res.headers["Cache-Control"], "no-store");
    assert.equal(chamadas.length, 0);
  });

  test("sucesso publica códigos de sete dígitos e cobertura complete", async (t) => {
    const codigos = codigosSinteticos(5001);
    const linhas = linhasDeReferencia(codigos);
    // Uma linha usa o caminho alternativo regiao-imediata para a UF.
    linhas[0] = {
      id: Number(codigos[0]),
      nome: "Município Sintético Alternativo",
      "regiao-imediata": {
        "regiao-intermediaria": { UF: { sigla: "YY", nome: "Outro Estado" } }
      }
    };
    comFetch(t, () => respostaJson(linhas));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 200);
    assert.equal(res.headers["Cache-Control"], CACHE_LONGO);
    assert.equal(res.body.data.length, 5001);
    assert.equal(res.body.metadata.recordCount, 5001);
    for (const municipio of res.body.data) {
      assert.match(municipio.code, /^\d{7}$/);
    }
    assert.equal(res.body.data[0].state, "YY");
    const coverage = res.body.metadata.coverage;
    assert.equal(coverage.status, "complete");
    assert.equal(coverage.referenceCount, 5001);
    assert.equal(coverage.missingCount, 0);
    assert.deepEqual(coverage.missingCodes, []);
    assert.equal(coverage.duplicateCount, 0);
  });

  test("ausência é divulgada como partial, nomeada e sem valor inventado", async (t) => {
    const codigos = codigosSinteticos(5001);
    const linhas = linhasDeReferencia(codigos);
    // Código válido sem nome e código inválido são descartados da publicação,
    // mas contam como ausentes na cobertura.
    linhas.push({ id: 2000001, nome: null });
    linhas.push({ id: 123, nome: "Código Curto" });
    comFetch(t, () => respostaJson(linhas));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 200);
    const coverage = res.body.metadata.coverage;
    assert.equal(coverage.status, "partial");
    assert.equal(coverage.referenceCount, 5003);
    assert.equal(coverage.returnedCount, 5001);
    assert.equal(coverage.missingCount, 2);
    // Só o código de sete dígitos pode ser nomeado em missingCodes.
    assert.deepEqual(coverage.missingCodes, ["2000001"]);
    assert.equal(coverage.missingMunicipalities.length, 2);
    // Nada é estimado ou preenchido: os ausentes não aparecem nos dados.
    assert.ok(!res.body.data.some((m) => m.code === "2000001"));
    assert.ok(!res.body.data.some((m) => m.code === "123"));
  });

  test("nome só de espaços não sai em branco e conta como ausente nomeado", async (t) => {
    const codigos = codigosSinteticos(5001);
    const linhas = linhasDeReferencia(codigos);
    // Nome válido com espaços nas bordas sai aparado, pelo mesmo trim
    // do cadastro de referência dos demais endpoints.
    linhas[0] = { ...linhas[0], nome: `  ${linhas[0].nome}  ` };
    // Nome só de espaços, ou que não é texto, não é nome publicado.
    linhas.push({ id: 2000001, nome: "   " });
    linhas.push({ id: 2000002, nome: "\t\n" });
    linhas.push({ id: 2000003, nome: 123 });
    comFetch(t, () => respostaJson(linhas));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 200);
    assert.equal(res.body.metadata.recordCount, 5001);
    assert.equal(res.body.data[0].name, `Município Sintético ${codigos[0]}`);
    for (const municipio of res.body.data) {
      assert.equal(typeof municipio.name, "string");
      assert.ok(municipio.name.length > 0);
      assert.equal(municipio.name, municipio.name.trim());
    }
    const coverage = res.body.metadata.coverage;
    // Cobertura parcial nunca sai como complete: os sem nome são
    // nomeados pelo código, com nome nulo, e não aparecem nos dados.
    assert.equal(coverage.status, "partial");
    assert.equal(coverage.referenceCount, 5004);
    assert.equal(coverage.returnedCount, 5001);
    assert.equal(coverage.missingCount, 3);
    assert.deepEqual(
      [...coverage.missingCodes].sort(),
      ["2000001", "2000002", "2000003"]
    );
    for (const ausente of coverage.missingMunicipalities) {
      assert.equal(ausente.name, null);
    }
    for (const codigo of ["2000001", "2000002", "2000003"]) {
      assert.ok(!res.body.data.some((m) => m.code === codigo));
    }
  });

  test("código duplicado é divulgado e rebaixa a cobertura para partial", async (t) => {
    const codigos = codigosSinteticos(5001);
    const linhas = linhasDeReferencia(codigos);
    linhas.push({ ...linhas[0] });
    comFetch(t, () => respostaJson(linhas));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 200);
    const coverage = res.body.metadata.coverage;
    assert.equal(coverage.status, "partial");
    assert.equal(coverage.returnedCount, 5002);
    assert.equal(coverage.duplicateCount, 1);
    assert.deepEqual(coverage.duplicateCodes, [codigos[0]]);
    assert.equal(coverage.missingCount, 1);
  });

  test("erro HTTP da fonte vira 502 controlado, sem cache", async (t) => {
    comFetch(t, () => respostaErroHttp(503));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 502);
    assert.equal(res.headers["Cache-Control"], "no-store");
    assert.equal(res.body.source, "IBGE");
    assert.ok(res.body.error);
  });

  test("JSON malformado da fonte vira 502 controlado", async (t) => {
    comFetch(t, () => respostaJsonMalformado());
    const res = await invocar(handler);
    assert.equal(res.statusCode, 502);
    assert.equal(res.headers["Cache-Control"], "no-store");
  });

  test("formato inesperado da fonte vira 502 controlado", async (t) => {
    comFetch(t, () => respostaJson({ nao: "é uma lista" }));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 502);
    assert.equal(res.headers["Cache-Control"], "no-store");
  });

  test("falha de rede ao consultar a fonte vira 502 controlado", async (t) => {
    comFetch(t, () => {
      throw new TypeError("fetch failed");
    });
    const res = await invocar(handler);
    assert.equal(res.statusCode, 502);
    assert.equal(res.headers["Cache-Control"], "no-store");
  });

  test("cadastro incompleto não é publicado como se fosse o universo", async (t) => {
    comFetch(t, () => respostaJson(linhasDeReferencia(codigosSinteticos(10))));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 502);
    assert.equal(res.headers["Cache-Control"], "no-store");
  });
});
