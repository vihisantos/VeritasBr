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
  function populationAbsence(coverage, municipalityCode) {
    const missingCodes = Array.isArray(coverage?.missingCodes) ? coverage.missingCodes : null;
    if (!missingCodes || !missingCodes.some(item => String(item) === String(municipalityCode))) {
      return null;
    }
    const returned = Number(coverage.returnedCount);
    const reference = Number(coverage.referenceCount);
    const counts = Number.isFinite(returned) && Number.isFinite(reference) && reference > 0
      ? " (" + returned.toLocaleString("pt-BR") + " de " + reference.toLocaleString("pt-BR") + " municípios retornados)"
      : "";
    return {
      title: "Sem valor de população na fonte consultada",
      text: "Este município consta no cadastro oficial de referência, mas não há valor de população do Censo 2022 para ele no conjunto consultado. "
        + "A cobertura da consulta é parcial" + counts + ", conforme os metadados da resposta da fonte IBGE/SIDRA, "
        + "e nenhum valor foi estimado ou preenchido. A causa da ausência não foi verificada."
    };
  }
  // coverage-helpers:end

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
    if (!record || record.value === null || record.value === undefined) {
      const absence = populationAbsence(populationResult.value.metadata?.coverage, code);
      populationCard.querySelector("h2").textContent = absence ? absence.title : "Dado indisponível";
      populationCard.querySelector("p").textContent = absence
        ? absence.text
        : "Não foi localizado um valor válido para este município no conjunto consultado.";
      return;
    }

    populationCard.querySelector("h2").textContent = Number(record.value).toLocaleString("pt-BR") + " habitantes";
    populationCard.querySelector("p").textContent = "Censo Demográfico 2022 · População residente. Data de referência: 1º de agosto de 2022. Fonte: IBGE/SIDRA, tabela 4709, variável 93.";
    const source = document.createElement("a");
    source.href = "https://sidra.ibge.gov.br/tabela/4709";
    source.target = "_blank";
    source.rel = "noreferrer";
    source.textContent = "Consultar tabela oficial ↗";
    source.style.cssText = "display:inline-block;margin-top:10px;color:var(--cyan);font-size:10px;font-weight:700";
    populationCard.append(source);
  });
})();
