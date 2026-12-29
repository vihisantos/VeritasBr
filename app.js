(() => {
  const endpoints = {
    mesh: "/api/v1/territorio/malha",
    municipalities: "/api/v1/territorio/municipios",
    population: "/api/v1/indicadores/populacao?year=2022"
  };
  const status = document.getElementById("map-status");
  const count = document.getElementById("feature-count");
  const tooltip = document.getElementById("map-tooltip");
  const stage = document.querySelector(".hero-map");
  const municipalitiesByCode = new Map();
  const populationByCode = new Map();
  let hoveredCode = null;
  let lastTouchCode = null;
  let populationLoaded = false;
  let populationCoverage = null;
  const heroFeatureCount = document.getElementById("hero-feature-count");
  const heroFeatureLabel = document.getElementById("hero-feature-label");

  document.getElementById("year").textContent = new Date().getFullYear();

  if (typeof maplibregl === "undefined") {
    const heroStat = heroFeatureStat(null, null);
    if (heroFeatureCount) heroFeatureCount.textContent = heroStat.value;
    if (heroFeatureLabel) heroFeatureLabel.textContent = heroStat.label;
    setStatus("Mapa indisponível neste navegador");
    const message = document.createElement("p");
    message.className = "map-error";
    message.textContent = "Não foi possível carregar o componente do mapa. Recarregue a página para tentar de novo.";
    stage.append(message);
    return;
  }

  const map = new maplibregl.Map({
    container: "map",
    style: {
      version: 8,
      sources: {},
      layers: [{ id: "background", type: "background", paint: { "background-color": "#071722" } }]
    },
    center: [-52, -14],
    zoom: 3.05,
    pitch: 0,
    bearing: 0,
    minZoom: 2.6,
    maxZoom: 9,
    attributionControl: false,
    dragRotate: false,
    touchPitch: false
  });

  map.addControl(new maplibregl.NavigationControl({ showCompass: false, visualizePitch: false }), "bottom-right");

  function setStatus(message) {
    if (status) status.textContent = message;
  }

  // coverage-helpers:start
  function coverageFrom(response) {
    const coverage = response?.metadata?.coverage;
    return coverage && typeof coverage === "object" ? coverage : null;
  }

  // Contagem só vale como inteiro de verdade, sem coerção: null, "", true,
  // negativo ou fracionário são valor ausente ou inválido, nunca zero.
  function isCount(value) {
    return typeof value === "number" && Number.isInteger(value) && value >= 0;
  }

  function coverageReferenceCount(coverage) {
    const reference = coverage?.referenceCount;
    return isCount(reference) && reference > 0 ? reference : null;
  }

  // Estado honesto da cobertura. Status ausente, desconhecido ou
  // "unverified" nunca vira completa. Se as contagens contradizem o status
  // (complete com ausentes, partial sem nenhum ausente), o estado cai para
  // não verificada em vez de afirmar o que os números desmentem.
  function coverageState(coverage) {
    if (!coverage || (coverage.status !== "complete" && coverage.status !== "partial")) {
      return "unverified";
    }
    const reference = coverageReferenceCount(coverage);
    const missing = coverage.missingCount;
    const returned = coverage.returnedCount;
    if (coverage.status === "complete") {
      if (isCount(missing) && missing > 0) return "unverified";
      if (reference !== null && isCount(returned) && returned < reference) return "unverified";
      return "complete";
    }
    if (isCount(missing) && missing === 0) return "unverified";
    return "partial";
  }

  // Municípios cobertos são referenceCount menos missingCount, nunca
  // returnedCount, que pelo contrato inclui duplicados e inesperados.
  // Qualquer contagem inválida ou divergente suprime o detalhe numérico,
  // mantendo só o estado da cobertura.
  function coverageCounts(coverage) {
    const reference = coverageReferenceCount(coverage);
    const missing = coverage?.missingCount;
    if (reference === null || !isCount(missing) || missing > reference) return null;
    if (coverage.status === "partial" && missing === 0) return null;
    if (coverage.status === "complete" && missing !== 0) return null;
    const covered = reference - missing;
    const returned = coverage.returnedCount;
    if (returned !== undefined && (!isCount(returned) || returned < covered)) return null;
    return { covered, reference };
  }

  function coverageLabel(state) {
    if (state === "partial") return "cobertura parcial";
    if (state === "complete") return "cobertura completa";
    return "cobertura não verificada";
  }

  function meshCountText(featureCount, coverage) {
    const rendered = isCount(featureCount) ? featureCount : null;
    let state = coverageState(coverage);
    const reference = coverageReferenceCount(coverage);
    // Menos feições renderizadas que o cadastro, com status complete, é
    // divergência: não se afirma cobertura completa.
    if (state === "complete" && rendered !== null && reference !== null && rendered < reference) {
      state = "unverified";
    }
    const counts = state === "unverified" ? null : coverageCounts(coverage);
    if (counts && (rendered === null || rendered >= counts.covered)) {
      return counts.covered.toLocaleString("pt-BR") + " de " + counts.reference.toLocaleString("pt-BR")
        + " feições territoriais · " + coverageLabel(state);
    }
    const base = rendered === null
      ? "feições territoriais"
      : rendered.toLocaleString("pt-BR") + " feições territoriais";
    return base + " · " + coverageLabel(state);
  }

  // Estatística do hero sem número duro no HTML: o valor vem da resposta
  // da malha. Com contagens válidas, mostra cobertas de referência e nomeia
  // o estado da cobertura; sem elas, mostra só as feições renderizadas com
  // o estado honesto, e sem feição nenhuma mostra ausência de contagem,
  // sem inventar número.
  function heroFeatureStat(featureCount, coverage) {
    const rendered = isCount(featureCount) ? featureCount : null;
    let state = coverageState(coverage);
    const reference = coverageReferenceCount(coverage);
    if (state === "complete" && rendered !== null && reference !== null && rendered < reference) {
      state = "unverified";
    }
    const counts = state === "unverified" ? null : coverageCounts(coverage);
    const label = coverageLabel(state).toUpperCase();
    if (counts && (rendered === null || rendered >= counts.covered)) {
      return {
        value: counts.covered.toLocaleString("pt-BR"),
        label: "DE " + counts.reference.toLocaleString("pt-BR")
          + " FEIÇÕES DO IBGE · " + label
      };
    }
    if (rendered !== null) {
      return {
        value: rendered.toLocaleString("pt-BR"),
        label: "FEIÇÕES DO IBGE · " + label
      };
    }
    return { value: "Sem dado", label: "FEIÇÕES DO IBGE · " + label };
  }

  // Tooltip de município sem população: só nomeia cobertura parcial quando
  // o estado validado da consulta é parcial, sem afirmar que a parcialidade
  // é a causa da ausência deste município. Partial contradito pelas
  // contagens já cai para não verificada em coverageState.
  function missingPopulationText(coverage) {
    if (coverageState(coverage) === "partial") {
      return "População não disponível nesta consulta, cuja cobertura é parcial.";
    }
    return "População não disponível nesta consulta.";
  }

  function populationStatusText(coverage) {
    const state = coverageState(coverage);
    if (state === "unverified") {
      return "Dados do Censo 2022 carregados · cobertura não verificada · fonte IBGE/SIDRA";
    }
    const counts = coverageCounts(coverage);
    const detail = counts
      ? ": " + counts.covered.toLocaleString("pt-BR") + " de " + counts.reference.toLocaleString("pt-BR") + " municípios"
      : "";
    return "Dados do Censo 2022 carregados · " + coverageLabel(state) + detail + " · fonte IBGE/SIDRA";
  }
  // coverage-helpers:end

  function updateHeroFeatureStat(featureCount, coverage) {
    const stat = heroFeatureStat(featureCount, coverage);
    if (heroFeatureCount && heroFeatureCount.textContent !== stat.value) {
      heroFeatureCount.textContent = stat.value;
    }
    if (heroFeatureLabel && heroFeatureLabel.textContent !== stat.label) {
      heroFeatureLabel.textContent = stat.label;
    }
  }

  async function getJson(url) {
    const response = await fetch(url, { headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error("HTTP " + response.status + " em " + url);
    return response.json();
  }

  function municipalityInfo(code) {
    return municipalitiesByCode.get(code) || null;
  }

  function renderTooltip(code, point) {
    const city = municipalityInfo(code);
    const population = populationByCode.get(code);
    tooltip.replaceChildren();

    const name = document.createElement("strong");
    const state = document.createElement("small");
    const residents = document.createElement("span");
    const source = document.createElement("small");

    name.textContent = city?.name || "Município";
    state.textContent = (city?.state ? city.state + " · " : "") + "Código IBGE " + code;

    if (population === undefined && !populationLoaded) {
      residents.textContent = "Carregando população do Censo 2022…";
    } else if (population === undefined || population === null) {
      residents.textContent = missingPopulationText(populationCoverage);
    } else {
      residents.textContent = Number(population).toLocaleString("pt-BR") + " habitantes";
    }
    source.textContent = "Censo 2022 · IBGE/SIDRA · referência: 01/08/2022";

    tooltip.append(name, state, residents, source);
    tooltip.classList.add("show");

    if (point && stage) {
      const bounds = stage.getBoundingClientRect();
      const left = Math.max(12, Math.min(point.x + 16, bounds.width - 285));
      const top = Math.max(12, Math.min(point.y + 16, bounds.height - 132));
      tooltip.style.left = left + "px";
      tooltip.style.top = top + "px";
    }
  }

  function hideTooltip() {
    hoveredCode = null;
    tooltip.classList.remove("show");
    map.getCanvas().style.cursor = "";
    if (map.getLayer("municipio-hover")) {
      map.setFilter("municipio-hover", ["==", ["get", "veritas_code"], ""]);
    }
  }

  function openMunicipality(code) {
    if (/^\d{7}$/.test(code)) {
      location.href = "/municipio.html?codigo=" + encodeURIComponent(code);
    }
  }

  function showMunicipality(code, point) {
    if (!/^\d{7}$/.test(code)) return;
    hoveredCode = code;
    map.getCanvas().style.cursor = "pointer";
    map.setFilter("municipio-hover", ["==", ["get", "veritas_code"], code]);
    renderTooltip(code, point);
  }

  async function loadSupplementaryData() {
    const [citiesResult, populationResult] = await Promise.allSettled([
      getJson(endpoints.municipalities),
      getJson(endpoints.population)
    ]);

    if (citiesResult.status === "fulfilled") {
      for (const city of citiesResult.value.data || []) municipalitiesByCode.set(city.code, city);
    } else {
      console.warn("Cadastro municipal indisponível:", citiesResult.reason);
    }

    if (populationResult.status === "fulfilled") {
      populationCoverage = coverageFrom(populationResult.value);
      for (const row of populationResult.value.data || []) {
        if (isCount(row.value)) populationByCode.set(row.municipalityCode, row.value);
      }
    } else {
      console.warn("População SIDRA indisponível:", populationResult.reason);
    }

    populationLoaded = true;
    if (hoveredCode) renderTooltip(hoveredCode);
    if (populationResult.status === "fulfilled") {
      setStatus(populationStatusText(coverageFrom(populationResult.value)));
    } else {
      setStatus("Mapa disponível · população temporariamente indisponível");
    }
  }

  map.on("error", event => console.error("MapLibre:", event.error || event));

  map.once("load", async () => {
    try {
      setStatus("Carregando território brasileiro…");
      const response = await getJson(endpoints.mesh);
      const geojson = response.data;
      if (geojson?.type !== "FeatureCollection" || !Array.isArray(geojson.features)) {
        throw new Error("A API territorial retornou uma geometria inválida.");
      }

      map.addSource("municipios", { type: "geojson", data: geojson, promoteId: "veritas_code" });
      map.addLayer({
        id: "municipios-base",
        type: "fill",
        source: "municipios",
        paint: { "fill-color": "#1b9aaa", "fill-opacity": 0.85, "fill-outline-color": "#b9f2e4" }
      });
      map.addLayer({
        id: "municipio-hover",
        type: "line",
        source: "municipios",
        paint: { "line-color": "#d8ff8d", "line-width": 2.5 },
        filter: ["==", ["get", "veritas_code"], ""]
      });

      if (count) count.textContent = meshCountText(geojson.features.length, coverageFrom(response));
      updateHeroFeatureStat(geojson.features.length, coverageFrom(response));
      map.resize();
      const brazilBounds = [[-74.2, -34.2], [-34.5, 5.4]];
      const fitBrazil = duration => map.fitBounds(brazilBounds, { padding: { top: 45, bottom: 45, left: 35, right: 35 }, duration });
      fitBrazil(0);
      window.addEventListener("resize", () => map.resize());
      setStatus("Mapa territorial carregado · carregando dados municipais…");

      map.on("mousemove", "municipios-base", event => {
        const feature = event.features?.[0];
        if (!feature) return;
        showMunicipality(String(feature.properties.veritas_code || ""), event.point);
      });
      map.on("mouseleave", "municipios-base", hideTooltip);
      map.on("click", "municipios-base", event => {
        const feature = event.features?.[0];
        if (!feature) return;
        const code = String(feature.properties.veritas_code || "");
        if (window.matchMedia("(hover: none)").matches) {
          if (lastTouchCode === code && tooltip.classList.contains("show")) {
            openMunicipality(code);
          } else {
            lastTouchCode = code;
            showMunicipality(code, event.point);
          }
        } else {
          openMunicipality(code);
        }
      });

      const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
      if (finePointer && !reduceMotion) {
        let cursorLngLat = null;
        let zoomFrame = null;
        const zoomStep = () => {
          zoomFrame = null;
          if (!cursorLngLat) return;
          const zoom = map.getZoom();
          const center = map.getCenter();
          const targetZoom = 7;
          if (zoom < targetZoom - 0.01) {
            map.jumpTo({
              center: [
                center.lng + (cursorLngLat.lng - center.lng) * 0.045,
                center.lat + (cursorLngLat.lat - center.lat) * 0.045
              ],
              zoom: zoom + (targetZoom - zoom) * 0.014
            });
            zoomFrame = requestAnimationFrame(zoomStep);
          }
        };
        map.on("mousemove", event => {
          cursorLngLat = event.lngLat;
          if (!zoomFrame) zoomFrame = requestAnimationFrame(zoomStep);
        });
        map.getCanvas().addEventListener("mouseleave", () => {
          cursorLngLat = null;
          if (zoomFrame) cancelAnimationFrame(zoomFrame);
          zoomFrame = null;
          hideTooltip();
          fitBrazil(900);
        });
      }

      loadSupplementaryData();
    } catch (error) {
      console.error("Falha ao carregar o mapa:", error);
      updateHeroFeatureStat(null, null);
      setStatus("Não foi possível carregar a malha municipal");
      const message = document.createElement("p");
      message.className = "map-error";
      message.textContent = "A malha territorial oficial está temporariamente indisponível. Tente novamente em instantes.";
      stage.append(message);
    }
  });
})();
