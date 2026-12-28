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

  document.getElementById("year").textContent = new Date().getFullYear();

  if (typeof maplibregl === "undefined") {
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

  function coverageReferenceCount(coverage) {
    const reference = Number(coverage?.referenceCount);
    return Number.isFinite(reference) && reference > 0 ? reference : null;
  }

  function meshCountText(featureCount, coverage) {
    const features = Number(featureCount);
    const rendered = Number.isFinite(features) ? features.toLocaleString("pt-BR") : "0";
    if (!coverage || (coverage.status !== "complete" && coverage.status !== "partial")) {
      return rendered + " feições territoriais · cobertura não verificada";
    }
    const reference = coverageReferenceCount(coverage);
    const base = reference === null
      ? rendered + " feições territoriais"
      : rendered + " de " + reference.toLocaleString("pt-BR") + " feições territoriais";
    return base + (coverage.status === "partial" ? " · cobertura parcial" : " · cobertura completa");
  }

  function populationStatusText(coverage) {
    if (!coverage || (coverage.status !== "complete" && coverage.status !== "partial")) {
      return "Dados do Censo 2022 carregados · cobertura não verificada · fonte IBGE/SIDRA";
    }
    const returned = Number(coverage.returnedCount);
    const reference = coverageReferenceCount(coverage);
    const detail = Number.isFinite(returned) && reference !== null
      ? ": " + returned.toLocaleString("pt-BR") + " de " + reference.toLocaleString("pt-BR") + " municípios"
      : "";
    const state = coverage.status === "partial" ? "parcial" : "completa";
    return "Dados do Censo 2022 carregados · cobertura " + state + detail + " · fonte IBGE/SIDRA";
  }
  // coverage-helpers:end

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
      residents.textContent = "População não disponível nesta consulta.";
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
      for (const row of populationResult.value.data || []) populationByCode.set(row.municipalityCode, row.value);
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
      setStatus("Não foi possível carregar a malha municipal");
      const message = document.createElement("p");
      message.className = "map-error";
      message.textContent = "A malha territorial oficial está temporariamente indisponível. Tente novamente em instantes.";
      stage.append(message);
    }
  });
})();
