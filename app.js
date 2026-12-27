(() => {
  const MESH_TOPOJSON = "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?intrarregiao=municipio&qualidade=minima&formato=application/json";
  const MESH_GEOJSON = "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?intrarregiao=municipio&qualidade=minima&formato=application/vnd.geo%2Bjson";
  const CITIES = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios";
  const POPULATION = "https://apisidra.ibge.gov.br/values/t/4709/n6/all/v/93/p/2022";
  const status = document.getElementById("map-status");
  const count = document.getElementById("feature-count");
  const search = document.getElementById("city-search");
  const results = document.getElementById("search-results");
  const tip = document.getElementById("map-tooltip");
  const brazilBounds = [[-74.2, -34.2], [-34.5, 5.4]];
  const citiesByCode = new Map();
  const populationByCode = new Map();
  let hoveredCode = null;

  document.getElementById("year").textContent = new Date().getFullYear();

  const map = new maplibregl.Map({
    container: "map",
    style: {
      version: 8,
      sources: {},
      layers: [
        {
          id: "background",
          type: "background",
          paint: { "background-color": "#071722" }
        }
      ]
    },
    center: [-52, -14],
    zoom: 3.1,
    pitch: 42,
    bearing: -8,
    maxPitch: 60,
    attributionControl: false
  });

  map.addControl(new maplibregl.NavigationControl({ showCompass: true }), "bottom-right");
  map.addControl(new maplibregl.ScaleControl({ maxWidth: 100, unit: "metric" }), "bottom-left");

  function setStatus(message) {
    if (status) status.textContent = message;
  }

  function municipalityCode(feature) {
    const raw = feature?.properties?.codarea ?? feature?.properties?.CD_MUN ?? feature?.id ?? "";
    const code = String(raw).replace(/\D/g, "");
    return /^\d{7}$/.test(code) ? code : "";
  }

  function normalizeFeatures(payload) {
    if (payload?.type === "FeatureCollection" && Array.isArray(payload.features)) {
      return payload;
    }

    if (payload?.type === "Topology" && payload.objects && window.topojson?.feature) {
      const entries = Object.entries(payload.objects);
      const selected = payload.objects.BRMU
        ? ["BRMU", payload.objects.BRMU]
        : entries.find(([name]) => /MU$/.test(name)) || entries[0];

      if (!selected?.[1]) throw new Error("A resposta TopoJSON não contém a malha municipal.");
      const converted = window.topojson.feature(payload, selected[1]);
      if (converted?.type === "FeatureCollection" && Array.isArray(converted.features)) return converted;
    }

    throw new Error("Formato de malha do IBGE não reconhecido.");
  }

  async function fetchMunicipalMesh() {
    let firstError;
    try {
      const response = await fetch(MESH_TOPOJSON);
      if (!response.ok) throw new Error("TopoJSON: HTTP " + response.status);
      return normalizeFeatures(await response.json());
    } catch (error) {
      firstError = error;
      console.warn("Falha na malha TopoJSON; tentando GeoJSON oficial.", error);
    }

    try {
      const response = await fetch(MESH_GEOJSON);
      if (!response.ok) throw new Error("GeoJSON: HTTP " + response.status);
      return normalizeFeatures(await response.json());
    } catch (error) {
      throw new Error("Não foi possível obter a malha municipal. " + (error?.message || firstError?.message || ""));
    }
  }

  async function fetchCities() {
    const response = await fetch(CITIES);
    if (!response.ok) throw new Error("Cadastro de localidades: HTTP " + response.status);
    const data = await response.json();
    if (!Array.isArray(data)) throw new Error("Resposta inesperada no cadastro de municípios.");

    for (const city of data) {
      const uf = city.microrregiao?.mesorregiao?.UF
        || city["regiao-imediata"]?.["regiao-intermediaria"]?.UF;
      citiesByCode.set(String(city.id), {
        id: String(city.id),
        nome: city.nome,
        uf: uf?.sigla || ""
      });
    }
  }

  function showTooltip(code) {
    const city = citiesByCode.get(code);
    tip.replaceChildren();

    const title = document.createElement("strong");
    const subtitle = document.createElement("small");
    const population = document.createElement("small");

    title.textContent = city?.nome || "Município";
    subtitle.textContent = (city?.uf ? city.uf + " · " : "") + "Código IBGE " + code;

    const value = populationByCode.get(code);
    if (value === undefined) {
      population.textContent = "População: carregando Censo 2022…";
    } else if (value === null) {
      population.textContent = "População: dado não localizado no Censo 2022";
    } else {
      population.textContent = "População residente: " + Number(value).toLocaleString("pt-BR") + " · Censo 2022";
    }

    tip.append(title, subtitle, population);
    tip.classList.add("show");
  }

  async function loadPopulation() {
    try {
      const response = await fetch(POPULATION);
      if (!response.ok) throw new Error("SIDRA: HTTP " + response.status);
      const rows = await response.json();
      if (!Array.isArray(rows)) throw new Error("Resposta inesperada do SIDRA.");

      for (const row of rows.slice(1)) {
        const code = String(row.D1C || "");
        const raw = String(row.V || "").trim();
        if (!/^\d{7}$/.test(code) || !raw || raw === "..." || raw === "-") continue;
        const value = Number(raw.replace(/\./g, "").replace(",", "."));
        if (Number.isFinite(value)) populationByCode.set(code, value);
      }

      setStatus("Malha oficial carregada · Censo 2022 disponível");
      if (hoveredCode) showTooltip(hoveredCode);
    } catch (error) {
      console.warn("População IBGE/SIDRA indisponível:", error);
      setStatus("Mapa carregado · população temporariamente indisponível");
      if (hoveredCode) showTooltip(hoveredCode);
    }
  }

  function openMunicipality(code) {
    if (!/^\d{7}$/.test(code)) return;
    location.href = "/municipio.html?codigo=" + encodeURIComponent(code);
  }

  function searchMunicipalities(query) {
    results.replaceChildren();
    const normalized = query.trim().normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
    if (normalized.length < 2) return;

    const matches = [...citiesByCode.values()]
      .filter(city => (city.nome + " " + city.uf).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().includes(normalized))
      .slice(0, 8);

    for (const city of matches) {
      const button = document.createElement("button");
      button.className = "search-result";
      const name = document.createElement("strong");
      const detail = document.createElement("small");
      name.textContent = city.nome;
      detail.textContent = city.uf + " · Código " + city.id;
      button.append(name, detail);
      button.addEventListener("click", () => openMunicipality(city.id));
      results.append(button);
    }

    if (!matches.length) {
      const empty = document.createElement("div");
      empty.className = "search-result";
      empty.textContent = citiesByCode.size ? "Nenhum município encontrado." : "Cadastro de municípios indisponível no momento.";
      results.append(empty);
    }
  }

  search.addEventListener("input", () => searchMunicipalities(search.value));
  document.getElementById("clear-search").addEventListener("click", () => {
    search.value = "";
    results.replaceChildren();
    search.focus();
  });
  document.getElementById("reset-map").addEventListener("click", () => {
    map.fitBounds(brazilBounds, { padding: 35, duration: 900, pitch: 42, bearing: -8 });
  });

  map.on("error", event => {
    console.error("Erro do MapLibre:", event.error || event);
    if (status.textContent === "Preparando mapa…") {
      setStatus("Inicializando visualização territorial…");
    }
  });

  map.once("load", async () => {
    try {
      setStatus("Carregando limites municipais oficiais…");
      const [meshResult, citiesResult] = await Promise.allSettled([
        fetchMunicipalMesh(),
        fetchCities()
      ]);

      if (meshResult.status !== "fulfilled") throw meshResult.reason;
      const mesh = meshResult.value;

      const features = mesh.features
        .map(feature => {
          const code = municipalityCode(feature);
          if (!code) return null;
          return {
            ...feature,
            properties: { ...(feature.properties || {}), veritas_code: code }
          };
        })
        .filter(Boolean);

      if (!features.length) throw new Error("A malha do IBGE não trouxe feições com código municipal de sete dígitos.");

      map.addSource("municipios", {
        type: "geojson",
        data: { type: "FeatureCollection", features },
        promoteId: "veritas_code"
      });

      map.addLayer({
        id: "municipios-base",
        type: "fill",
        source: "municipios",
        paint: { "fill-color": "#176a78", "fill-opacity": 0.72 }
      });

      map.addLayer({
        id: "municipios-3d",
        type: "fill-extrusion",
        source: "municipios",
        paint: {
          "fill-extrusion-color": ["interpolate", ["linear"], ["zoom"], 3, "#176a78", 7, "#249d9c", 10, "#55c8bb"],
          "fill-extrusion-height": ["interpolate", ["linear"], ["zoom"], 3, 35, 7, 160, 11, 520],
          "fill-extrusion-base": 0,
          "fill-extrusion-opacity": 0.78,
          "fill-extrusion-vertical-gradient": true
        }
      });

      map.addLayer({
        id: "municipios-borda",
        type: "line",
        source: "municipios",
        paint: {
          "line-color": "#8ce5d5",
          "line-width": ["interpolate", ["linear"], ["zoom"], 3, 0.15, 7, 0.55, 10, 1.1],
          "line-opacity": 0.78
        }
      });

      map.addLayer({
        id: "municipio-hover",
        type: "line",
        source: "municipios",
        paint: { "line-color": "#d8ff8d", "line-width": 2.5 },
        filter: ["==", ["get", "veritas_code"], ""]
      });

      count.textContent = features.length.toLocaleString("pt-BR") + " feições municipais";
      map.fitBounds(brazilBounds, { padding: 35, duration: 0, pitch: 42, bearing: -8 });

      if (citiesResult.status === "rejected") {
        console.warn("Cadastro de municípios indisponível; o mapa continuará navegável por código IBGE.", citiesResult.reason);
        setStatus("Malha oficial carregada · nomes temporariamente indisponíveis");
      } else {
        setStatus("Malha oficial carregada · buscando população do Censo 2022");
      }

      map.on("mousemove", "municipios-3d", event => {
        const feature = event.features?.[0];
        if (!feature) return;
        const code = feature.properties.veritas_code;
        hoveredCode = code;
        map.getCanvas().style.cursor = "pointer";
        map.setFilter("municipio-hover", ["==", ["get", "veritas_code"], code]);
        showTooltip(code);
      });

      map.on("mouseleave", "municipios-3d", () => {
        hoveredCode = null;
        map.getCanvas().style.cursor = "";
        map.setFilter("municipio-hover", ["==", ["get", "veritas_code"], ""]);
        tip.classList.remove("show");
      });

      map.on("click", "municipios-3d", event => {
        const feature = event.features?.[0];
        if (feature) openMunicipality(feature.properties.veritas_code);
      });

      loadPopulation();
    } catch (error) {
      console.error("Falha ao montar o mapa municipal:", error);
      setStatus("Não foi possível carregar a malha municipal");
      count.textContent = "Fonte oficial indisponível";
      const message = document.createElement("div");
      message.className = "load-error";
      message.textContent = "O mapa não conseguiu carregar os limites oficiais do IBGE. Atualize a página para tentar novamente.";
      document.querySelector(".map-stage").append(message);
    }
  });
})();