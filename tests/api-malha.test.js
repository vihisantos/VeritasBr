// Testes de api/v1/territorio/malha.js (malha municipal em GeoJSON).
// Critério 11 da issue #19: códigos, ausência de dados, respostas inválidas
// e falhas de API, incluindo a falha da fonte complementar de referência.
// Fontes oficiais são sempre simuladas, nenhum dado real.

const { describe, test } = require("node:test");
const assert = require("node:assert/strict");

const handler = require("../api/v1/territorio/malha.js");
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

function feicao(codigo) {
  return {
    type: "Feature",
    properties: { codarea: codigo },
    geometry: {
      type: "Polygon",
      coordinates: [[[0, 0], [1, 0], [1, 1], [0, 0]]]
    }
  };
}

function colecao(codigos) {
  return { type: "FeatureCollection", features: codigos.map(feicao) };
}

// Roteia o fetch falso: malha é a fonte principal, localidades é a
// referência complementar. Cada lado pode ser trocado por um cenário.
function roteador({ malha, referencia }) {
  return (url) => {
    if (url.includes("/malhas/")) return malha();
    if (url.includes("/localidades/")) return referencia();
    throw new Error(`URL inesperada no teste: ${url}`);
  };
}

describe("GET /api/v1/territorio/malha", { concurrency: false }, () => {
  test("método diferente de GET retorna 405 com Allow e sem cache", async (t) => {
    const chamadas = comFetch(t, () => {
      throw new Error("fetch não deveria ser chamado");
    });
    const res = await invocar(handler, { method: "DELETE" });
    assert.equal(res.statusCode, 405);
    assert.equal(res.headers.Allow, "GET");
    assert.equal(res.headers["Cache-Control"], "no-store");
    assert.equal(chamadas.length, 0);
  });

  test("sucesso publica veritas_code de sete dígitos e cobertura complete", async (t) => {
    const codigos = codigosSinteticos(5001);
    comFetch(t, roteador({
      malha: () => respostaJson(colecao(codigos)),
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 200);
    assert.equal(res.headers["Cache-Control"], CACHE_LONGO);
    assert.equal(res.body.data.type, "FeatureCollection");
    assert.equal(res.body.metadata.featureCount, 5001);
    for (const feature of res.body.data.features) {
      assert.match(feature.properties.veritas_code, /^\d{7}$/);
    }
    const coverage = res.body.metadata.coverage;
    assert.equal(coverage.status, "complete");
    assert.equal(coverage.referenceCount, 5001);
    assert.equal(coverage.missingCount, 0);
    assert.deepEqual(coverage.missingCodes, []);
  });

  test("campo de código alternativo é usado quando o primeiro não valida", async (t) => {
    const codigos = codigosSinteticos(5001);
    const payload = colecao(codigos);
    payload.features[0] = {
      type: "Feature",
      properties: { codarea: "inválido", CD_MUN: codigos[0] },
      geometry: payload.features[0].geometry
    };
    // Feição sem nenhum código válido é descartada, não publicada sem chave.
    payload.features.push({
      type: "Feature",
      properties: { codarea: "abc" },
      geometry: payload.features[0].geometry
    });
    comFetch(t, roteador({
      malha: () => respostaJson(payload),
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 200);
    assert.equal(res.body.metadata.featureCount, 5001);
    assert.equal(res.body.data.features[0].properties.veritas_code, codigos[0]);
    assert.equal(res.body.metadata.coverage.status, "complete");
  });

  test("ausência na malha é partial, nomeada e sem geometria inventada", async (t) => {
    const codigos = codigosSinteticos(5001);
    const referencia = [...codigos, "2000001"];
    comFetch(t, roteador({
      malha: () => respostaJson(colecao(codigos)),
      referencia: () => respostaJson(linhasDeReferencia(referencia))
    }));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 200);
    assert.equal(res.headers["Cache-Control"], CACHE_LONGO);
    const coverage = res.body.metadata.coverage;
    assert.equal(coverage.status, "partial");
    assert.equal(coverage.referenceCount, 5002);
    assert.equal(coverage.returnedCount, 5001);
    assert.equal(coverage.missingCount, 1);
    assert.deepEqual(coverage.missingCodes, ["2000001"]);
    assert.equal(coverage.missingMunicipalities[0].code, "2000001");
    assert.ok(coverage.missingMunicipalities[0].name);
    // Nenhuma geometria é estimada: o ausente não ganha feição.
    assert.ok(!res.body.data.features.some(
      (f) => f.properties.veritas_code === "2000001"
    ));
  });

  test("duplicado e inesperado são divulgados sem esconder a cobertura", async (t) => {
    const codigos = codigosSinteticos(5001);
    const payload = colecao([...codigos, codigos[0], "2999999"]);
    comFetch(t, roteador({
      malha: () => respostaJson(payload),
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 200);
    const coverage = res.body.metadata.coverage;
    assert.equal(coverage.returnedCount, 5003);
    assert.equal(coverage.duplicateCount, 1);
    assert.deepEqual(coverage.duplicateCodes, [codigos[0]]);
    assert.equal(coverage.unexpectedCount, 1);
    assert.deepEqual(coverage.unexpectedCodes, ["2999999"]);
    assert.equal(coverage.missingCount, 0);
    // Decisão registrada: duplicado sozinho, com referência independente,
    // não rebaixa o status, porque não mascara ausência, e complete não
    // afirma unicidade. As feições repetidas saem como a fonte retornou.
    assert.equal(coverage.status, "complete");
    assert.equal(
      res.body.data.features.filter(
        (f) => f.properties.veritas_code === codigos[0]
      ).length,
      2
    );
    assert.match(coverage.limitation, /duplicateCodes/);
    assert.match(coverage.limitation, /complete não afirma unicidade/);
  });

  test("duplicado acompanhado de ausente continua partial pelo ausente", async (t) => {
    const codigos = codigosSinteticos(5001);
    const payload = colecao([...codigos, codigos[0]]);
    const referencia = [...codigos, "2000001"];
    comFetch(t, roteador({
      malha: () => respostaJson(payload),
      referencia: () => respostaJson(linhasDeReferencia(referencia))
    }));
    const res = await invocar(handler);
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

  test("feição sem geometria não é publicada nem conta como município coberto", async (t) => {
    const codigos = codigosSinteticos(5007);
    const payload = colecao(codigos);
    // Nenhuma destas feições tem geometria para publicar, em nenhuma
    // grafia: ausente, nula, vazia, sem tipo, sem coordenadas ou com
    // coordenadas vazias.
    const semGeometria = [
      undefined,
      null,
      {},
      { coordinates: [[[0, 0], [1, 0], [1, 1], [0, 0]]] },
      { type: "Polygon" },
      { type: "Polygon", coordinates: [] }
    ];
    semGeometria.forEach((geometry, i) => {
      payload.features[i] = { ...payload.features[i], geometry };
    });
    comFetch(t, roteador({
      malha: () => respostaJson(payload),
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 200);
    assert.equal(res.body.metadata.featureCount, 5001);
    for (const feature of res.body.data.features) {
      assert.ok(feature.geometry);
      assert.ok(Array.isArray(feature.geometry.coordinates));
      assert.ok(feature.geometry.coordinates.length > 0);
    }
    const coverage = res.body.metadata.coverage;
    // Cobertura parcial nunca sai como complete por feição sem geometria:
    // os municípios dela são nomeados como ausentes, sem geometria
    // estimada ou preenchida.
    assert.equal(coverage.status, "partial");
    assert.equal(coverage.returnedCount, 5001);
    assert.equal(coverage.missingCount, semGeometria.length);
    assert.deepEqual(
      [...coverage.missingCodes].sort(),
      codigos.slice(0, semGeometria.length).sort()
    );
    for (const codigo of codigos.slice(0, semGeometria.length)) {
      assert.ok(!res.body.data.features.some(
        (f) => f.properties.veritas_code === codigo
      ));
    }
  });

  test("feição sem geometria também não entra na conta sem referência", async (t) => {
    const codigos = codigosSinteticos(5002);
    const payload = colecao(codigos);
    payload.features[0] = { ...payload.features[0], geometry: null };
    comFetch(t, roteador({
      malha: () => respostaJson(payload),
      referencia: () => respostaErroHttp(500)
    }));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 200);
    // Falha da referência complementar não derruba a malha, e a feição
    // sem geometria continua fora da publicação e da conta.
    assert.equal(res.body.metadata.featureCount, 5001);
    const coverage = res.body.metadata.coverage;
    assert.equal(coverage.status, "unverified");
    assert.equal(coverage.returnedCount, 5001);
  });

  test("falha da referência rebaixa para unverified e mantém a malha", async (t) => {
    const codigos = codigosSinteticos(5001);
    comFetch(t, roteador({
      malha: () => respostaJson(colecao(codigos)),
      referencia: () => respostaErroHttp(500)
    }));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 200);
    // Cobertura não verificada não fica no cache longo.
    assert.equal(res.headers["Cache-Control"], CACHE_CURTO);
    assert.equal(res.body.metadata.featureCount, 5001);
    const coverage = res.body.metadata.coverage;
    assert.equal(coverage.status, "unverified");
    assert.equal(coverage.referenceCount, null);
    assert.equal(coverage.missingCount, null);
    assert.equal(coverage.missingCodes, null);
    assert.equal(coverage.returnedCount, 5001);
  });

  test("referência com código duplicado é tratada como não verificável", async (t) => {
    const codigos = codigosSinteticos(5001);
    const linhas = linhasDeReferencia(codigos);
    linhas.push({ ...linhas[0] });
    comFetch(t, roteador({
      malha: () => respostaJson(colecao(codigos)),
      referencia: () => respostaJson(linhas)
    }));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 200);
    assert.equal(res.headers["Cache-Control"], CACHE_CURTO);
    assert.equal(res.body.metadata.coverage.status, "unverified");
    assert.equal(res.body.metadata.featureCount, 5001);
  });

  test("erro HTTP da fonte principal vira 502 controlado, sem cache", async (t) => {
    const codigos = codigosSinteticos(5001);
    comFetch(t, roteador({
      malha: () => respostaErroHttp(502),
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 502);
    assert.equal(res.headers["Cache-Control"], "no-store");
    assert.equal(res.body.source, "IBGE");
  });

  test("JSON malformado da fonte principal vira 502 controlado", async (t) => {
    const codigos = codigosSinteticos(5001);
    comFetch(t, roteador({
      malha: () => respostaJsonMalformado(),
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 502);
    assert.equal(res.headers["Cache-Control"], "no-store");
  });

  test("formato GeoJSON inesperado vira 502 controlado", async (t) => {
    const codigos = codigosSinteticos(5001);
    comFetch(t, roteador({
      malha: () => respostaJson({ type: "Feature", features: "não é lista" }),
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 502);
    assert.equal(res.headers["Cache-Control"], "no-store");
  });

  test("falha de rede na fonte principal vira 502 controlado", async (t) => {
    const codigos = codigosSinteticos(5001);
    comFetch(t, roteador({
      malha: () => {
        throw new TypeError("fetch failed");
      },
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 502);
    assert.equal(res.headers["Cache-Control"], "no-store");
  });

  test("malha com feições válidas insuficientes não é publicada", async (t) => {
    const codigos = codigosSinteticos(5001);
    comFetch(t, roteador({
      malha: () => respostaJson(colecao(codigosSinteticos(10))),
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handler);
    assert.equal(res.statusCode, 502);
    assert.equal(res.headers["Cache-Control"], "no-store");
  });
});
