(() => {
  const code = (new URLSearchParams(location.search).get("codigo") || "").replace(/\D/g, "");
  const name = document.getElementById("city-name");
  const state = document.getElementById("city-state");
  const label = document.getElementById("city-code");
  const populationCard = document.querySelector(".card");

  if (!/^\d{7}$/.test(code)) {
    name.textContent = "Município não identificado";
    state.textContent = "Volte ao mapa e selecione um município válido.";
    label.textContent = "Código IBGE: inválido";
    return;
  }

  label.textContent = "Código IBGE: " + code;

  // coverage-helpers:start
  // Contagem só vale como inteiro de verdade, sem coerção: null, "", true,
  // negativo ou fracionário são valor ausente ou inválido, nunca zero.
  function isCount(value) {
    return typeof value === "number" && Number.isInteger(value) && value >= 0;
  }

  // Valor de população só vale como inteiro não negativo de verdade:
  // "", false, NaN ou texto caem no caminho de ausência, nunca viram
  // "0 habitantes" nem "NaN habitantes".
  function isValidPopulationValue(value) {
    return isCount(value);
  }

  function populationAbsence(coverage, municipalityCode) {
    // Ausência nomeada só com cobertura parcial declarada: status complete
    // ou unverified, mesmo com o código em missingCodes, fica no genérico.
    if (!coverage || coverage.status !== "partial") return null;
    // Partial contradito por missingCount igual a zero não afirma parcial,
    // mesmo com o código em missingCodes: cai no card genérico, igual ao
    // estado não verificado das outras superfícies.
    if (isCount(coverage.missingCount) && coverage.missingCount === 0) return null;
    const missingCodes = Array.isArray(coverage.missingCodes) ? coverage.missingCodes : null;
    if (!missingCodes || !missingCodes.some(item => String(item) === String(municipalityCode))) {
      return null;
    }
    // Municípios cobertos são referenceCount menos missingCount, nunca
    // returnedCount, que pelo contrato inclui duplicados e inesperados.
    // Contagem inválida ou divergente suprime só o detalhe numérico.
    const reference = isCount(coverage.referenceCount) && coverage.referenceCount > 0
      ? coverage.referenceCount
      : null;
    const missing = coverage.missingCount;
    let counts = "";
    if (reference !== null && isCount(missing) && missing >= 1 && missing <= reference) {
      const covered = reference - missing;
      const returned = coverage.returnedCount;
      if (returned === undefined || (isCount(returned) && returned >= covered)) {
        counts = " (" + covered.toLocaleString("pt-BR") + " de " + reference.toLocaleString("pt-BR") + " municípios retornados)";
      }
    }
    return {
      title: "Sem valor de população na fonte consultada",
      text: "Este município consta no cadastro oficial de referência, mas não há valor de população do Censo 2022 para ele no conjunto consultado. "
        + "A cobertura da consulta é parcial" + counts + ", conforme os metadados da resposta da fonte IBGE/SIDRA, tabela 4709, variável 93, "
        + "e nenhum valor foi estimado ou preenchido. A causa da ausência não foi verificada.",
      sourceUrl: "https://sidra.ibge.gov.br/tabela/4709",
      sourceLabel: "Consultar tabela oficial ↗"
    };
  }
  // coverage-helpers:end

  function appendSourceLink(url, labelText) {
    const source = document.createElement("a");
    source.href = url;
    source.target = "_blank";
    source.rel = "noreferrer";
    source.textContent = labelText;
    source.style.cssText = "display:inline-block;margin-top:10px;color:var(--cyan);font-size:10px;font-weight:700";
    populationCard.append(source);
  }

  function getJson(url) {
    return fetch(url).then(response => {
      if (!response.ok) throw new Error("HTTP " + response.status + " em " + url);
      return response.json();
    });
  }

  Promise.allSettled([
    getJson("/api/v1/territorio/municipios"),
    getJson("/api/v1/indicadores/populacao?year=2022")
  ]).then(([municipalitiesResult, populationResult]) => {
    if (municipalitiesResult.status === "fulfilled") {
      const city = (municipalitiesResult.value.data || []).find(item => item.code === code);
      if (city) {
        name.textContent = city.name;
        state.textContent = city.stateName ? city.stateName + " · " + city.state : "Brasil";
        document.title = city.name + " — VERITAS BRASIL";
      } else {
        name.textContent = "Município não localizado";
        state.textContent = "O código não foi localizado no cadastro oficial consultado.";
      }
    } else {
      console.error(municipalitiesResult.reason);
      name.textContent = "Não foi possível carregar o município";
      state.textContent = "O cadastro oficial está temporariamente indisponível.";
    }

    if (populationResult.status !== "fulfilled") {
      console.error(populationResult.reason);
      populationCard.querySelector("h2").textContent = "População temporariamente indisponível";
      populationCard.querySelector("p").textContent = "A consulta ao IBGE/SIDRA falhou agora. Nenhum valor foi estimado ou preenchido artificialmente.";
      return;
    }

    const record = (populationResult.value.data || []).find(item => item.municipalityCode === code);
    if (!record || !isValidPopulationValue(record.value)) {
      const absence = populationAbsence(populationResult.value.metadata?.coverage, code);
      populationCard.querySelector("h2").textContent = absence ? absence.title : "Dado indisponível";
      populationCard.querySelector("p").textContent = absence
        ? absence.text
        : "Não foi localizado um valor válido para este município no conjunto consultado.";
      appendSourceLink(
        absence ? absence.sourceUrl : "https://sidra.ibge.gov.br/tabela/4709",
        absence ? absence.sourceLabel : "Consultar tabela oficial ↗"
      );
      return;
    }

    populationCard.querySelector("h2").textContent = record.value.toLocaleString("pt-BR") + " habitantes";
    populationCard.querySelector("p").textContent = "Censo Demográfico 2022 · População residente. Data de referência: 1º de agosto de 2022. Fonte: IBGE/SIDRA, tabela 4709, variável 93.";
    appendSourceLink("https://sidra.ibge.gov.br/tabela/4709", "Consultar tabela oficial ↗");
  });
})();
