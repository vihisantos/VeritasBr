// Cenários complementares dos endpoints de malha e população (issue #42,
// M5 e M6): falha da fonte complementar de referência e campos alternativos
// de código da malha. Arquivo próprio para não conflitar com frentes que
// editam os testes de malha e população. Fontes oficiais são sempre
// simuladas com fixtures sintéticas, nenhum dado real e nenhuma rede.

const { describe, test } = require("node:test");
const assert = require("node:assert/strict");

const handlerMalha = require("../api/v1/territorio/malha.js");
const handlerPopulacao = require("../api/v1/indicadores/populacao.js");
const {
  CACHE_CURTO,
  codigosSinteticos,
  linhasDeReferencia,
  respostaJson,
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

// Linhas sintéticas no formato do SIDRA: primeira linha é o cabeçalho.
function linhasSidra(codigos) {
  return [
    { D1C: "Município (Código)", V: "Valor" },
    ...codigos.map((code) => ({ D1C: code, V: "1000" }))
  ];
}

function roteadorMalha({ malha, referencia }) {
  return (url) => {
    if (url.includes("/malhas/")) return malha();
    if (url.includes("/localidades/")) return referencia();
    throw new Error(`URL inesperada no teste: ${url}`);
  };
}

function roteadorPopulacao({ sidra, referencia }) {
  return (url) => {
    if (url.includes("apisidra")) return sidra();
    if (url.includes("/localidades/")) return referencia();
    throw new Error(`URL inesperada no teste: ${url}`);
  };
}

// Falha da fonte complementar nunca derruba o dado principal nem vira
// cobertura complete: o principal sai publicado, a cobertura sai
// unverified com as contagens da referência nulas e cache curto.
function assertPrincipalSemReferencia(res, totalPrincipal) {
  assert.equal(res.statusCode, 200);
  assert.equal(res.headers["Cache-Control"], CACHE_CURTO);
  const coverage = res.body.metadata.coverage;
  assert.equal(coverage.status, "unverified");
  assert.notEqual(coverage.status, "complete");
  assert.equal(coverage.returnedCount, totalPrincipal);
  assert.equal(coverage.referenceCount, null);
  assert.equal(coverage.missingCount, null);
  assert.equal(coverage.missingCodes, null);
  assert.equal(coverage.missingMunicipalities, null);
  assert.equal(coverage.unexpectedCount, null);
  assert.equal(coverage.unexpectedCodes, null);
}

describe("falha da fonte complementar de referência (M5)", { concurrency: false }, () => {
  test("malha: JSON malformado da referência mantém a malha e rebaixa para unverified", async (t) => {
    const codigos = codigosSinteticos(5001);
    comFetch(t, roteadorMalha({
      malha: () => respostaJson(colecao(codigos)),
      referencia: () => respostaJsonMalformado()
    }));
    const res = await invocar(handlerMalha);
    assertPrincipalSemReferencia(res, 5001);
    assert.equal(res.body.metadata.featureCount, 5001);
    assert.equal(res.body.data.features.length, 5001);
  });

  test("malha: falha de rede na referência mantém a malha e rebaixa para unverified", async (t) => {
    const codigos = codigosSinteticos(5001);
    comFetch(t, roteadorMalha({
      malha: () => respostaJson(colecao(codigos)),
      referencia: () => {
        throw new TypeError("fetch failed");
      }
    }));
    const res = await invocar(handlerMalha);
    assertPrincipalSemReferencia(res, 5001);
    assert.equal(res.body.metadata.featureCount, 5001);
    assert.equal(res.body.data.features.length, 5001);
  });

  test("malha: referência insuficiente ou em formato inesperado não fecha complete", async (t) => {
    const codigos = codigosSinteticos(5001);
    // Referência abaixo do piso de 5.000, mesmo sendo subconjunto exato da
    // malha: medir contra esse universo reduzido declararia complete
    // escondendo municípios, então ela é tratada como não verificável.
    comFetch(t, roteadorMalha({
      malha: () => respostaJson(colecao(codigos)),
      referencia: () => respostaJson(linhasDeReferencia(codigos.slice(0, 4999)))
    }));
    let res = await invocar(handlerMalha);
    assertPrincipalSemReferencia(res, 5001);
    assert.equal(res.body.metadata.featureCount, 5001);

    comFetch(t, roteadorMalha({
      malha: () => respostaJson(colecao(codigos)),
      referencia: () => respostaJson({ nao: "é lista" })
    }));
    res = await invocar(handlerMalha);
    assertPrincipalSemReferencia(res, 5001);
    assert.equal(res.body.metadata.featureCount, 5001);
  });

  test("população: JSON malformado da referência mantém a população e rebaixa para unverified", async (t) => {
    const codigos = codigosSinteticos(5001);
    comFetch(t, roteadorPopulacao({
      sidra: () => respostaJson(linhasSidra(codigos)),
      referencia: () => respostaJsonMalformado()
    }));
    const res = await invocar(handlerPopulacao, { method: "GET", query: {} });
    assertPrincipalSemReferencia(res, 5001);
    assert.equal(res.body.metadata.recordCount, 5001);
    assert.equal(res.body.data.length, 5001);
    // Nenhum valor é estimado por causa da falha complementar.
    for (const registro of res.body.data) {
      assert.equal(registro.value, 1000);
    }
  });

  test("população: falha de rede na referência mantém a população e rebaixa para unverified", async (t) => {
    const codigos = codigosSinteticos(5001);
    comFetch(t, roteadorPopulacao({
      sidra: () => respostaJson(linhasSidra(codigos)),
      referencia: () => {
        throw new TypeError("fetch failed");
      }
    }));
    const res = await invocar(handlerPopulacao, { method: "GET", query: {} });
    assertPrincipalSemReferencia(res, 5001);
    assert.equal(res.body.metadata.recordCount, 5001);
    assert.equal(res.body.data.length, 5001);
  });

  test("população: referência insuficiente ou em formato inesperado não fecha complete", async (t) => {
    const codigos = codigosSinteticos(5001);
    // Referência abaixo do piso de 5.000, mesmo sendo subconjunto exato da
    // tabela: medir contra esse universo reduzido declararia complete
    // escondendo municípios, então ela é tratada como não verificável.
    comFetch(t, roteadorPopulacao({
      sidra: () => respostaJson(linhasSidra(codigos)),
      referencia: () => respostaJson(linhasDeReferencia(codigos.slice(0, 4999)))
    }));
    let res = await invocar(handlerPopulacao, { method: "GET", query: {} });
    assertPrincipalSemReferencia(res, 5001);
    assert.equal(res.body.metadata.recordCount, 5001);

    comFetch(t, roteadorPopulacao({
      sidra: () => respostaJson(linhasSidra(codigos)),
      referencia: () => respostaJson({ nao: "é lista" })
    }));
    res = await invocar(handlerPopulacao, { method: "GET", query: {} });
    assertPrincipalSemReferencia(res, 5001);
    assert.equal(res.body.metadata.recordCount, 5001);
  });
});

describe("campos alternativos de código da malha (M6)", { concurrency: false }, () => {
  test("CD_MUNICIPIO é aceito como código, sozinho, numérico e após campos inválidos", async (t) => {
    const codigos = codigosSinteticos(5001);
    const payload = colecao(codigos);
    const geometria = payload.features[0].geometry;
    payload.features[0] = {
      type: "Feature",
      properties: { CD_MUNICIPIO: codigos[0] },
      geometry: geometria
    };
    payload.features[1] = {
      type: "Feature",
      properties: { CD_MUNICIPIO: Number(codigos[1]) },
      geometry: geometria
    };
    payload.features[2] = {
      type: "Feature",
      properties: { codarea: "inválido", CD_MUN: "123", CD_MUNICIPIO: codigos[2] },
      geometry: geometria
    };
    comFetch(t, roteadorMalha({
      malha: () => respostaJson(payload),
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handlerMalha);
    assert.equal(res.statusCode, 200);
    assert.equal(res.body.metadata.featureCount, 5001);
    assert.equal(res.body.data.features[0].properties.veritas_code, codigos[0]);
    assert.equal(res.body.data.features[1].properties.veritas_code, codigos[1]);
    assert.equal(res.body.data.features[2].properties.veritas_code, codigos[2]);
    assert.equal(res.body.metadata.coverage.status, "complete");
    assert.equal(res.body.metadata.coverage.missingCount, 0);
  });

  test("feature.id é aceito como código, sozinho, numérico e após campos inválidos", async (t) => {
    const codigos = codigosSinteticos(5001);
    const payload = colecao(codigos);
    const geometria = payload.features[0].geometry;
    payload.features[0] = {
      type: "Feature",
      id: codigos[0],
      properties: {},
      geometry: geometria
    };
    payload.features[1] = {
      type: "Feature",
      id: Number(codigos[1]),
      properties: {},
      geometry: geometria
    };
    payload.features[2] = {
      type: "Feature",
      id: codigos[2],
      properties: { codarea: "inválido", CD_MUN: "123", CD_MUNICIPIO: "abc" },
      geometry: geometria
    };
    comFetch(t, roteadorMalha({
      malha: () => respostaJson(payload),
      referencia: () => respostaJson(linhasDeReferencia(codigos))
    }));
    const res = await invocar(handlerMalha);
    assert.equal(res.statusCode, 200);
    assert.equal(res.body.metadata.featureCount, 5001);
    assert.equal(res.body.data.features[0].properties.veritas_code, codigos[0]);
    assert.equal(res.body.data.features[1].properties.veritas_code, codigos[1]);
    assert.equal(res.body.data.features[2].properties.veritas_code, codigos[2]);
    assert.equal(res.body.metadata.coverage.status, "complete");
    assert.equal(res.body.metadata.coverage.missingCount, 0);
  });
});
