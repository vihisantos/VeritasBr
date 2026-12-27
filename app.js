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
      setStatus("Dados do Censo 2022 carregados · fonte IBGE/SIDRA");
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
        paint: { "fill-color": "#167f83", "fill-opacity": 0.78, "fill-outline-color": "#9ce4d7" }
      });
      map.addLayer({
        id: "municipio-hover",
        type: "line",
        source: "municipios",
        paint: { "line-color": "#d8ff8d", "line-width": 2.5 },
        filter: ["==", ["get", "veritas_code"], ""]
      });

      count.textContent = geojson.features.length.toLocaleString("pt-BR") + " feições territoriais";
      map.fitBounds([[-74.2, -34.2], [-34.5, 5.4]], { padding: { top: 45, bottom: 45, left: 35, right: 35 }, duration: 0 });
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
