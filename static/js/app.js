/* Lógica del Observatorio Geográfico de Seguridad Territorial — Colombia */

const COLOMBIA_BOUNDS = [
  [-4.4, -81.9],
  [13.6, -66.7],
];

const ESTADO = {
  mapa: null,
  capaBaseActual: null,
  capasBase: {},
  capaDepartamentos: null,
  capaMunicipios: null,
  capaMarcadores: null,
  capaCalor: null,
  capaCoca: null,
  capaIncaut: null,
  capaOficial: null,
  datosOficial: null,
  datosIncaut: null,
  datosCoca: null,
  capaJurisdicciones: null,
  capaCentros: null,
  geoDeptosData: null,
  geoMpiosData: null,
  cargandoMpios: false,
  jurisdiccionesPorDepto: {},
  incidentes: [],
  puntosCalor: [],
  incidenteActivoId: null,
  proximaActualizacionIso: null,
  marcadoresPorId: {},
  modoEstatico: false,
  bundleEstatico: null,
};

const COLOR_TIPO = {
  "Ataque con explosivos": "#ef4444",
  "Ataque con dron explosivo": "#dc2626",
  "Emboscada": "#f97316",
  "Incursión armada": "#ea580c",
  "Hostigamiento": "#f59e0b",
  "Combate / Confrontación armada": "#a855f7",
  "Atentado contra infraestructura": "#38bdf8",
};

function formatearFecha(iso) {
  if (!iso) return "--";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("es-CO", {
    year: "numeric",
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function contarFuentesEspecificas(inc) {
  return (inc.fuentes || []).filter((f) => f.enlace_especifico !== false).length;
}

function escaparHtml(texto) {
  const div = document.createElement("div");
  div.textContent = texto ?? "";
  return div.innerHTML;
}

function cambiarVistaMovil(vista) {
  const ws = document.querySelector(".workspace");
  if (!ws) return;
  ws.setAttribute("data-mobile-view", vista);
  document.querySelectorAll(".mobile-tab").forEach((b) => {
    b.classList.toggle("active", b.dataset.view === vista);
  });
  if (vista === "map" && ESTADO.mapa) {
    setTimeout(() => ESTADO.mapa.invalidateSize(), 120);
  }
}

function inicializarMapa() {
  const mapa = L.map("map", {
    center: [4.5709, -74.2973],
    zoom: 6,
    minZoom: 5,
    maxZoom: 18,
    maxBounds: [
      [-6.5, -84.0],
      [15.5, -64.5],
    ],
    maxBoundsViscosity: 0.7,
  });

  ESTADO.capasBase = {
    osm: L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; Colaboradores de OpenStreetMap",
      maxZoom: 19,
    }),
    topo: L.tileLayer("https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenTopoMap (CC-BY-SA)",
      maxZoom: 17,
    }),
    satellite: L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
      {
        attribution: "Imágenes &copy; Esri",
        maxZoom: 18,
      }
    ),
    carto_light: L.tileLayer("https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png", {
      attribution: "&copy; OpenStreetMap &copy; CARTO",
      maxZoom: 19,
    }),
  };

  ESTADO.capaBaseActual = ESTADO.capasBase.osm.addTo(mapa);
  ESTADO.capaDepartamentos = L.layerGroup().addTo(mapa);
  ESTADO.capaMunicipios = L.layerGroup();
  ESTADO.capaCoca = L.layerGroup();
  ESTADO.capaIncaut = L.layerGroup();
  ESTADO.capaOficial = L.layerGroup();
  mapa.createPane("oficialPane");
  mapa.getPane("oficialPane").style.zIndex = 460;
  mapa.createPane("incautPane");
  mapa.getPane("incautPane").style.zIndex = 450;
  mapa.createPane("cocaPane");
  mapa.getPane("cocaPane").style.zIndex = 399; // debajo del mapa de calor y de los límites
  ESTADO.capaJurisdicciones = L.layerGroup();
  ESTADO.capaCentros = L.layerGroup();
  // Panel propio para los puntos: queda por encima de los polígonos de departamentos y
  // municipios, que de otro modo interceptan el clic y el detalle del evento no se abre.
  mapa.createPane("marcadores");
  mapa.getPane("marcadores").style.zIndex = 620;
  ESTADO.capaMarcadores = L.layerGroup().addTo(mapa);
  ESTADO.mapa = mapa;

  mapa.fitBounds(COLOMBIA_BOUNDS, { padding: [14, 14] });
  mapa.on("zoomend", actualizarVisibilidadPorZoom);
}

async function actualizarVisibilidadPorZoom() {
  if (!ESTADO.mapa) return;
  const zoom = ESTADO.mapa.getZoom();
  const lbl = document.getElementById("lbl-zoom-nivel");
  const chkMpios = document.getElementById("layer-mpios");

  if (zoom >= 12) {
    lbl.textContent = `Nivel vereda / corregimiento (zoom ${zoom})`;
  } else if (zoom >= 8) {
    lbl.textContent = `Nivel municipal (zoom ${zoom})`;
  } else {
    lbl.textContent = `Vista nacional / departamental (zoom ${zoom})`;
  }

  if (chkMpios.checked && zoom >= 8) {
    await asegurarCapaMunicipios();
    if (!ESTADO.mapa.hasLayer(ESTADO.capaMunicipios)) {
      ESTADO.mapa.addLayer(ESTADO.capaMunicipios);
    }
  } else if (!chkMpios.checked || zoom < 8) {
    if (ESTADO.mapa.hasLayer(ESTADO.capaMunicipios)) {
      ESTADO.mapa.removeLayer(ESTADO.capaMunicipios);
    }
  }
}

async function inicializarDatosBase() {
  try {
    const resCat = await fetch("/api/catalogos");
    if (!resCat.ok) throw new Error("Sin backend API");
    const cat = await resCat.json();
    const resJur = await fetch("/api/jurisdicciones");
    const jur = await resJur.json();
    poblarCatalogos(cat, jur);
  } catch {
    // Modo estático (por ejemplo, GitHub Pages)
    ESTADO.modoEstatico = true;
    const res = await fetch("data/static_bundle.json");
    ESTADO.bundleEstatico = await res.json();
    poblarCatalogos(ESTADO.bundleEstatico.catalogos, ESTADO.bundleEstatico.jurisdicciones);
    document.getElementById("btn-actualizar-ahora").style.display = "none";
  }

  await cargarCapaDepartamentos();
  await actualizarVisibilidadPorZoom();
}

function poblarCatalogos(data, dataJur) {
  ESTADO.jurisdiccionesPorDepto = dataJur.por_departamento || {};

  const selDepto = document.getElementById("filter-depto");
  data.departamentos.forEach((d) => {
    const opt = document.createElement("option");
    opt.value = d;
    opt.textContent = d;
    selDepto.appendChild(opt);
  });

  const selTipo = document.getElementById("filter-tipo");
  data.tipos_evento.forEach((t) => {
    const opt = document.createElement("option");
    opt.value = t;
    opt.textContent = t;
    selTipo.appendChild(opt);
  });

  const selVict = document.getElementById("filter-victima");
  data.clases_victimas.forEach((v) => {
    const opt = document.createElement("option");
    opt.value = v;
    opt.textContent = v;
    selVict.appendChild(opt);
  });

  // Capitales y corregimientos clave
  (data.centros_poblados || []).forEach((cp) => {
    const esCap = cp.tipo === "Capital departamental";
    const m = L.circleMarker([cp.lat, cp.lon], {
      radius: esCap ? 5 : 3.5,
      color: "#0f172a",
      weight: 1.2,
      fillColor: esCap ? "#2563eb" : "#0ea5e9",
      fillOpacity: 0.85,
    });
    m.bindTooltip(`${cp.nombre} (${cp.tipo}) — ${cp.departamento}`);
    ESTADO.capaCentros.addLayer(m);
  });

  // Zonas operacionales militares/policiales
  (dataJur.zonas || []).forEach((z) => {
    const circulo = L.circle([z.lat, z.lon], {
      radius: z.radio_m,
      color: "#0369a1",
      weight: 1.5,
      dashArray: "5 5",
      fillColor: "#38bdf8",
      fillOpacity: 0.1,
    });
    circulo.bindPopup(
      `<strong>${escaparHtml(z.unidad)}</strong><br/>` +
        `Departamento: ${escaparHtml(z.departamento)}<br/>` +
        `Policía: ${escaparHtml(z.policia)}<br/>` +
        `<small>${escaparHtml(z.detalle)}</small>`
    );
    ESTADO.capaJurisdicciones.addLayer(circulo);
  });
}

async function cargarCapaDepartamentos() {
  if (!ESTADO.geoDeptosData) {
    const res = await fetch("static/data/colombia_departamentos.geojson");
    ESTADO.geoDeptosData = await res.json();
  }
  renderizarCapaDepartamentos();
}

function renderizarCapaDepartamentos() {
  if (!ESTADO.geoDeptosData) return;
  ESTADO.capaDepartamentos.clearLayers();

  const conteoPorDepto = {};
  ESTADO.incidentes.forEach((inc) => {
    conteoPorDepto[inc.departamento] = (conteoPorDepto[inc.departamento] || 0) + 1;
  });
  const deptoSeleccionado = document.getElementById("filter-depto").value;

  const geo = L.geoJSON(ESTADO.geoDeptosData, {
    style: (feature) => {
      const nombre = feature.properties.NOMBRE_DPT_CLEAN || feature.properties.NOMBRE_DPT;
      const n = conteoPorDepto[nombre] || 0;
      const activo = deptoSeleccionado === nombre;
      let fillColor = "#1e293b";
      let fillOpacity = 0.06;
      if (n >= 3) {
        fillColor = "#dc2626";
        fillOpacity = 0.22;
      } else if (n >= 1) {
        fillColor = "#f59e0b";
        fillOpacity = 0.16;
      }
      return {
        color: activo ? "#0284c7" : "#1e293b",
        weight: activo ? 2.6 : 1.3,
        opacity: 0.85,
        fillColor,
        fillOpacity: activo ? 0.24 : fillOpacity,
      };
    },
    onEachFeature: (feature, layer) => {
      const nombre = feature.properties.NOMBRE_DPT_CLEAN || feature.properties.NOMBRE_DPT;
      const n = conteoPorDepto[nombre] || 0;
      const jur = ESTADO.jurisdiccionesPorDepto[nombre];
      const jurTxt = jur
        ? `<br/><small>Ejército: ${escaparHtml(jur.division)}</small><br/><small>Policía: ${escaparHtml(jur.policia)}</small>`
        : "";
      layer.bindTooltip(
        `<strong>${escaparHtml(nombre)}</strong> • Incidentes: <strong>${n}</strong>${jurTxt}`,
        { sticky: true }
      );
      layer.on("click", () => {
        const sel = document.getElementById("filter-depto");
        if (sel.value === nombre) {
          sel.value = "Todos";
          ESTADO.mapa.fitBounds(COLOMBIA_BOUNDS, { padding: [14, 14] });
        } else {
          sel.value = nombre;
          ESTADO.mapa.fitBounds(layer.getBounds(), { padding: [24, 24], maxZoom: 10 });
        }
        cargarIncidentes();
      });
    },
  });

  ESTADO.capaDepartamentos.addLayer(geo);
}

async function asegurarCapaMunicipios() {
  if (ESTADO.geoMpiosData || ESTADO.cargandoMpios) return;
  ESTADO.cargandoMpios = true;
  try {
    const res = await fetch("static/data/colombia_municipios.geojson");
    ESTADO.geoMpiosData = await res.json();
    const geo = L.geoJSON(ESTADO.geoMpiosData, {
      style: {
        color: "#475569",
        weight: 0.8,
        opacity: 0.65,
        fillOpacity: 0.02,
      },
      onEachFeature: (feature, layer) => {
        const p = feature.properties;
        const mpio = p.NOMBRE_MPI_CLEAN || p.NOMBRE_MPI;
        const dpto = p.NOMBRE_DPT_CLEAN || p.NOMBRE_DPT;
        layer.bindTooltip(
          `<strong>${escaparHtml(mpio)}</strong> (${escaparHtml(dpto)})<br/><small>Cód. DANE: ${escaparHtml(p.MPIOS || "")}</small>`,
          { sticky: true }
        );
        layer.on("click", () => {
          ESTADO.mapa.fitBounds(layer.getBounds(), { padding: [20, 20], maxZoom: 13 });
        });
      },
    });
    ESTADO.capaMunicipios.addLayer(geo);
  } finally {
    ESTADO.cargandoMpios = false;
  }
}


// ---- Capa de cultivos de coca por municipio (MinJusticia / UNODC-SIMCI) ----
function colorCoca(ha) {
  return ha > 5000 ? "#00441b" : ha > 2000 ? "#006d2c" : ha > 1000 ? "#238b45"
    : ha > 500 ? "#41ab5d" : ha > 100 ? "#74c476" : ha > 0 ? "#a1d99b" : "transparent";
}

function normalizarNombre(t) {
  return (t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
}

async function asegurarCapaCoca() {
  if (ESTADO.datosCoca) return;
  const [rc, rg] = await Promise.all([
    fetch("static/data/coca_municipal.json"),
    ESTADO.geoMpiosData ? Promise.resolve(null) : fetch("static/data/colombia_municipios.geojson"),
  ]);
  ESTADO.datosCoca = await rc.json();
  if (rg) ESTADO.geoMpiosData = await rg.json();
  const coca = ESTADO.datosCoca.mpios;
  const geo = L.geoJSON(ESTADO.geoMpiosData, {
    pane: "cocaPane",
    filter: (f) => coca[f.properties.MPIOS],
    style: (f) => ({
      color: "#00441b", weight: 0.6, opacity: 0.8,
      fillColor: colorCoca(coca[f.properties.MPIOS][2]), fillOpacity: 0.7,
    }),
    onEachFeature: (f, layer) => {
      const p = f.properties, v = coca[p.MPIOS];
      layer.bindTooltip(
        `<strong>${escaparHtml(p.NOMBRE_MPI_CLEAN || p.NOMBRE_MPI)}</strong> (${escaparHtml(p.NOMBRE_DPT_CLEAN || p.NOMBRE_DPT)})<br/>` +
        `Coca: <strong>${v[2].toLocaleString("es-CO")} ha</strong> (${ESTADO.datosCoca.anios[2]})<br/>` +
        `<small>${ESTADO.datosCoca.anios[1]}: ${v[1].toLocaleString("es-CO")} ha · ${ESTADO.datosCoca.anios[0]}: ${v[0].toLocaleString("es-CO")} ha</small>`,
        { sticky: true }
      );
    },
  });
  ESTADO.capaCoca.addLayer(geo);
}

function renderizarPanelCoca() {
  const el = document.getElementById("coca-panel");
  if (!el || !ESTADO.datosCoca || !ESTADO.geoMpiosData) return;
  const coca = ESTADO.datosCoca.mpios;
  const info = {};
  ESTADO.geoMpiosData.features.forEach((f) => {
    const p = f.properties;
    info[normalizarNombre(p.NOMBRE_MPI_CLEAN || p.NOMBRE_MPI) + "|" + normalizarNombre(p.NOMBRE_DPT_CLEAN || p.NOMBRE_DPT)] = p.MPIOS;
  });
  const eventos = {};
  let conCoca = 0, sinCoca = 0, sinMatch = 0;
  ESTADO.incidentes.forEach((inc) => {
    const cod = info[normalizarNombre(inc.municipio) + "|" + normalizarNombre(inc.departamento)];
    if (!cod) { sinMatch += 1; return; }
    eventos[cod] = (eventos[cod] || 0) + 1;
    if (coca[cod] && coca[cod][2] > 0) conCoca += 1; else sinCoca += 1;
  });
  const nombre = {};
  ESTADO.geoMpiosData.features.forEach((f) => { nombre[f.properties.MPIOS] = f.properties.NOMBRE_MPI_CLEAN || f.properties.NOMBRE_MPI; });
  const top = Object.entries(coca).sort((a, b) => b[1][2] - a[1][2]).slice(0, 8);
  const filas = top.map(([c, v]) =>
    `<tr><td>${escaparHtml(nombre[c] || c)}</td><td>${v[2].toLocaleString("es-CO")}</td><td>${eventos[c] || 0}</td></tr>`).join("");
  const total = conCoca + sinCoca;
  el.innerHTML = `
    <p><strong>${conCoca}</strong> de ${total} eventos visibles ocurrieron en municipios con coca (${coca ? Object.keys(coca).length : 0} municipios de 1.122 tienen).
    <small>Es solo un cruce descriptivo: no prueba causalidad y los eventos vienen de prensa.</small></p>
    <table class="coca-tabla"><thead><tr><th>Municipio</th><th>ha ${ESTADO.datosCoca.anios[2]}</th><th>Eventos</th></tr></thead><tbody>${filas}</tbody></table>
    <small>Fuente: MinJusticia / UNODC-SIMCI (datos.gov.co). ${sinMatch ? sinMatch + " eventos sin municipio identificable." : ""}</small>`;
}

// ---- Capa de incautaciones de cocaína por municipio (MinDefensa, datos.gov.co) ----
async function asegurarCapaIncaut() {
  if (ESTADO.datosIncaut) return;
  const [ri, rg] = await Promise.all([
    fetch("static/data/incautaciones.json"),
    ESTADO.geoMpiosData ? Promise.resolve(null) : fetch("static/data/colombia_municipios.geojson"),
  ]);
  ESTADO.datosIncaut = await ri.json();
  if (rg) ESTADO.geoMpiosData = await rg.json();
  const inc = ESTADO.datosIncaut.mpios;
  ESTADO.geoMpiosData.features.forEach((f) => {
    const kg = inc[f.properties.MPIOS];
    if (!kg || kg < 1000) return; // se dibujan los municipios con 1.000 kg o más
    const c = L.geoJSON(f).getBounds().getCenter();
    const radio = Math.min(20, Math.max(5, Math.sqrt(kg) / 12));
    const m = L.circleMarker(c, {
      pane: "incautPane", radius: radio, color: "#111827", weight: 2,
      fillColor: "#ffffff", fillOpacity: 0.25, dashArray: "3 3",
    });
    m.bindTooltip(
      `<strong>${escaparHtml(f.properties.NOMBRE_MPI_CLEAN || f.properties.NOMBRE_MPI)}</strong> (${escaparHtml(f.properties.NOMBRE_DPT_CLEAN || f.properties.NOMBRE_DPT)})<br/>` +
      `Incautado: <strong>${kg.toLocaleString("es-CO")} kg</strong> de cocaína`,
      { sticky: true }
    );
    ESTADO.capaIncaut.addLayer(m);
  });
}

function renderizarPanelIncaut() {
  const el = document.getElementById("incaut-panel");
  if (!el || !ESTADO.datosIncaut || !ESTADO.geoMpiosData) return;
  const d = ESTADO.datosIncaut, nombre = {};
  ESTADO.geoMpiosData.features.forEach((f) => { nombre[f.properties.MPIOS] = f.properties.NOMBRE_MPI_CLEAN || f.properties.NOMBRE_MPI; });
  const fmt = (n) => n.toLocaleString("es-CO");
  const top = Object.entries(d.mpios).sort((a, b) => b[1] - a[1]).slice(0, 6)
    .map(([c, kg]) => `<tr><td>${escaparHtml(nombre[c] || c)}</td><td>${fmt(kg)}</td></tr>`).join("");
  const ext = d.exterior.slice(0, 6)
    .map(([n, kg]) => `<tr><td>${escaparHtml(n.charAt(0) + n.slice(1).toLowerCase())}</td><td>${fmt(kg)}</td></tr>`).join("");
  const pct = Math.round(100 * d.total_exterior_kg / (d.total_exterior_kg + d.total_colombia_kg));
  el.innerHTML = `
    <p>Periodo ${escaparHtml(d.periodo)}. En municipios de Colombia: <strong>${fmt(d.total_colombia_kg)} kg</strong>.
    Reportado en el exterior o aguas internacionales (con apoyo de la Fuerza Pública): <strong>${fmt(d.total_exterior_kg)} kg</strong> (${pct} %).</p>
    <table class="coca-tabla"><thead><tr><th>Municipio</th><th>kg</th></tr></thead><tbody>${top}</tbody></table>
    <table class="coca-tabla"><thead><tr><th>Exterior</th><th>kg</th></tr></thead><tbody>${ext}</tbody></table>
    <small>Un decomiso muestra dónde se interceptó la droga, no dónde se produjo ni qué ruta siguió. Fuente: MinDefensa (datos.gov.co). Círculos: municipios con 1.000 kg o más.</small>`;
}

// ---- Terrorismo y bajas de la Fuerza Pública, datos oficiales de MinDefensa (12 meses) ----
async function asegurarCapaOficial() {
  if (ESTADO.datosOficial) return;
  const [ro, rg] = await Promise.all([
    fetch("static/data/oficial_fp.json"),
    ESTADO.geoMpiosData ? Promise.resolve(null) : fetch("static/data/colombia_municipios.geojson"),
  ]);
  ESTADO.datosOficial = await ro.json();
  if (rg) ESTADO.geoMpiosData = await rg.json();
  const of = ESTADO.datosOficial.mpios;
  ESTADO.geoMpiosData.features.forEach((f) => {
    const v = of[f.properties.MPIOS];
    if (!v || (v[0] < 5 && v[1] + v[2] < 5)) return; // solo municipios con al menos 5 casos o bajas
    const c = L.geoJSON(f).getBounds().getCenter();
    const radio = Math.min(18, Math.max(4, 3 + Math.sqrt(v[0] * 4 + v[1] * 6 + v[2])));
    const m = L.circleMarker(c, {
      pane: "oficialPane", radius: radio, color: "#111827", weight: 1.5,
      fillColor: "#475569", fillOpacity: 0.5,
    });
    m.bindTooltip(
      `<strong>${escaparHtml(f.properties.NOMBRE_MPI_CLEAN || f.properties.NOMBRE_MPI)}</strong> (${escaparHtml(f.properties.NOMBRE_DPT_CLEAN || f.properties.NOMBRE_DPT)})<br/>` +
      `Terrorismo (casos): <strong>${v[0]}</strong><br/>` +
      `Fuerza Pública: <strong>${v[1]}</strong> asesinados · <strong>${v[2]}</strong> heridos`,
      { sticky: true }
    );
    ESTADO.capaOficial.addLayer(m);
  });
}

function renderizarPanelOficial() {
  const el = document.getElementById("oficial-panel");
  if (!el || !ESTADO.datosOficial || !ESTADO.geoMpiosData) return;
  const d = ESTADO.datosOficial, nombre = {};
  ESTADO.geoMpiosData.features.forEach((f) => { nombre[f.properties.MPIOS] = f.properties.NOMBRE_MPI_CLEAN || f.properties.NOMBRE_MPI; });
  const fmt = (n) => n.toLocaleString("es-CO");
  const top = Object.entries(d.mpios).sort((a, b) => b[1][0] - a[1][0]).slice(0, 6)
    .map(([c, v]) => `<tr><td>${escaparHtml(nombre[c] || c)}</td><td>${v[0]}</td><td>${v[1]}</td><td>${v[2]}</td></tr>`).join("");
  const fechas = ESTADO.incidentes.map((i) => (i.fecha_hora || "").slice(0, 10)).filter(Boolean).sort();
  const mensual = Math.round(d.total_terrorismo / 12);
  const comparacion = fechas.length
    ? `Tu mapa tiene <strong>${fechas.length}</strong> eventos (${escaparHtml(fechas[0])} a ${escaparHtml(fechas[fechas.length - 1])}); el dato oficial promedia unos <strong>${fmt(mensual)}</strong> casos de terrorismo al mes. El mapa recoge solo lo que publica la prensa, así que es una fracción.`
    : "";
  el.innerHTML = `
    <p>Periodo ${escaparHtml(d.periodo)}: <strong>${fmt(d.total_terrorismo)}</strong> casos de terrorismo;
    Fuerza Pública en servicio: <strong>${fmt(d.total_asesinados)}</strong> asesinados y <strong>${fmt(d.total_heridos)}</strong> heridos.</p>
    <table class="coca-tabla"><thead><tr><th>Municipio</th><th>Casos</th><th>Ases.</th><th>Her.</th></tr></thead><tbody>${top}</tbody></table>
    <p>${comparacion}</p>
    <small>Fuente: MinDefensa (datos.gov.co). Cada dato tiene un rezago de semanas y las cifras se corrigen después. Círculos: municipios con 5 o más casos o bajas.</small>`;
}

function obtenerFiltrosActuales() {
  return {
    q: document.getElementById("filter-q").value.trim(),
    departamento: document.getElementById("filter-depto").value,
    tipo_evento: document.getElementById("filter-tipo").value,
    tipo_victima: document.getElementById("filter-victima").value,
    estado_verificacion: document.getElementById("filter-verificacion").value,
    fecha_desde: document.getElementById("filter-desde").value,
    fecha_hasta: document.getElementById("filter-hasta").value,
  };
}

function filtrarLocalmente(lista, f) {
  const claveMap = {
    "Fuerza Pública": "fuerza_publica",
    "Civiles": "civiles",
    "Integrantes de GAO / Grupos Armados Ilegales": "grupos_armados_ilegales",
  };
  return lista.filter((inc) => {
    if (f.departamento !== "Todos" && inc.departamento !== f.departamento) return false;
    if (f.tipo_evento !== "Todos" && inc.tipo_evento !== f.tipo_evento) return false;
    if (f.estado_verificacion !== "Todos" && inc.estado_verificacion !== f.estado_verificacion) return false;
    if (f.fecha_desde && inc.fecha_hora.slice(0, 10) < f.fecha_desde) return false;
    if (f.fecha_hasta && inc.fecha_hora.slice(0, 10) > f.fecha_hasta) return false;
    if (f.tipo_victima !== "Todos") {
      const k = claveMap[f.tipo_victima];
      if (k && inc.victimas[k].fallecidos + inc.victimas[k].heridos === 0) return false;
    }
    if (f.q) {
      const texto = `${inc.titulo} ${inc.municipio} ${inc.vereda_corregimiento} ${inc.departamento} ${JSON.stringify(inc.responsabilidad_territorial)}`.toLowerCase();
      if (!texto.includes(f.q.toLowerCase())) return false;
    }
    return true;
  });
}

function calcularEstadisticasLocales(incidentes) {
  const dv = {
    fuerza_publica: { fallecidos: 0, heridos: 0 },
    civiles: { fallecidos: 0, heridos: 0 },
    grupos_armados_ilegales: { fallecidos: 0, heridos: 0 },
  };
  const porDepto = {};
  let confirmados = 0;
  let sinConfirmar = 0;

  incidentes.forEach((inc) => {
    if (inc.estado_verificacion === "confirmado") confirmados += 1;
    else sinConfirmar += 1;
    porDepto[inc.departamento] = (porDepto[inc.departamento] || 0) + 1;
    Object.keys(dv).forEach((k) => {
      dv[k].fallecidos += inc.victimas[k].fallecidos;
      dv[k].heridos += inc.victimas[k].heridos;
    });
  });

  return {
    total_incidentes: incidentes.length,
    confirmados,
    sin_confirmar: sinConfirmar,
    total_fallecidos: dv.fuerza_publica.fallecidos + dv.civiles.fallecidos + dv.grupos_armados_ilegales.fallecidos,
    desglose_victimas: dv,
    por_departamento: Object.entries(porDepto).sort((a, b) => b[1] - a[1]),
  };
}

async function cargarIncidentes() {
  const f = obtenerFiltrosActuales();

  if (ESTADO.modoEstatico && ESTADO.bundleEstatico) {
    const filtrados = filtrarLocalmente(ESTADO.bundleEstatico.incidentes, f);
    ESTADO.incidentes = filtrados;
    ESTADO.puntosCalor = filtrados.map((inc) => [
      inc.latitud,
      inc.longitud,
      Math.min(1.0, Number((0.45 + inc.total_fallecidos * 0.25 + inc.total_heridos * 0.12).toFixed(2))),
    ]);
    document.getElementById("lbl-ultima-actualizacion").textContent =
      `Base verificada exportada: ${formatearFecha(ESTADO.bundleEstatico.generado_en)}`;
    document.getElementById("lbl-proxima-actualizacion").textContent =
      "Modo consulta pública (GitHub Pages)";
    renderizarMapa();
    renderizarCapaDepartamentos();
    renderizarEstadisticas(calcularEstadisticasLocales(filtrados));
    renderizarListaLateral();
    return;
  }

  const params = new URLSearchParams();
  if (f.q) params.set("q", f.q);
  if (f.departamento !== "Todos") params.set("departamento", f.departamento);
  if (f.tipo_evento !== "Todos") params.set("tipo_evento", f.tipo_evento);
  if (f.tipo_victima !== "Todos") params.set("tipo_victima", f.tipo_victima);
  if (f.estado_verificacion !== "Todos") params.set("estado_verificacion", f.estado_verificacion);
  if (f.fecha_desde) params.set("fecha_desde", f.fecha_desde);
  if (f.fecha_hasta) params.set("fecha_hasta", f.fecha_hasta);

  const qs = params.toString();
  const url = qs ? `/api/incidentes?${qs}` : "/api/incidentes";
  const res = await fetch(url);
  const data = await res.json();

  ESTADO.incidentes = data.incidentes || [];
  ESTADO.puntosCalor = data.puntos_calor || [];

  actualizarEstadoSincronizacion(data.estado_actualizacion);
  renderizarMapa();
  renderizarCapaDepartamentos();
  renderizarEstadisticas(data.estadisticas);
  renderizarListaLateral();
  if (document.getElementById("layer-coca")?.checked) renderizarPanelCoca();
  if (document.getElementById("layer-oficial")?.checked) renderizarPanelOficial();
}

function renderizarMapa() {
  ESTADO.capaMarcadores.clearLayers();
  ESTADO.marcadoresPorId = {};

  ESTADO.incidentes.forEach((inc) => {
    const color = COLOR_TIPO[inc.tipo_evento] || "#ef4444";
    const esConfirmado = inc.estado_verificacion === "confirmado";
    const totalAfectados = inc.total_fallecidos + inc.total_heridos;
    const radio = Math.min(14, Math.max(7, 6 + Math.sqrt(totalAfectados)));

    const marker = L.circleMarker([inc.latitud, inc.longitud], {
      pane: "marcadores",
      radius: radio,
      color: esConfirmado ? "#ffffff" : "#fbbf24",
      weight: esConfirmado ? 2.2 : 2.6,
      dashArray: esConfirmado ? null : "4 3",
      fillColor: color,
      fillOpacity: 0.92,
    });

    const estadoTxt = esConfirmado
      ? `Confirmado (${contarFuentesEspecificas(inc)} fuentes)`
      : "Sin confirmar";

    marker.bindTooltip(
      `<strong>${escaparHtml(inc.municipio)}, ${escaparHtml(inc.departamento)}</strong><br/>` +
        `${escaparHtml(inc.tipo_evento)} • ${escaparHtml(estadoTxt)}<br/>` +
        `Fallecidos: ${inc.total_fallecidos} | Heridos: ${inc.total_heridos}`,
      { direction: "top" }
    );

    marker.on("click", () => abrirDetalleIncidente(inc.id, true));
    ESTADO.capaMarcadores.addLayer(marker);
    ESTADO.marcadoresPorId[inc.id] = marker;
  });

  if (ESTADO.capaCalor) {
    ESTADO.mapa.removeLayer(ESTADO.capaCalor);
    ESTADO.capaCalor = null;
  }
  if (typeof L.heatLayer === "function" && ESTADO.puntosCalor.length > 0) {
    ESTADO.capaCalor = L.heatLayer(ESTADO.puntosCalor, {
      radius: 32,
      blur: 22,
      maxZoom: 11,
      gradient: { 0.25: "#38bdf8", 0.5: "#f59e0b", 0.75: "#f97316", 1.0: "#ef4444" },
    });
    if (document.getElementById("layer-heat").checked) {
      ESTADO.capaCalor.addTo(ESTADO.mapa);
    }
  }
}

function renderizarEstadisticas(est) {
  document.getElementById("kpi-total").textContent = est.total_incidentes;
  document.getElementById("kpi-confirmados").textContent = est.confirmados;
  document.getElementById("kpi-sin-confirmar").textContent = est.sin_confirmar;
  document.getElementById("kpi-fallecidos").textContent = est.total_fallecidos;

  const dv = est.desglose_victimas;
  document.getElementById("victim-summary").innerHTML = `
    <div class="victim-row">
      <span>Fuerza Pública</span>
      <strong>${dv.fuerza_publica.fallecidos} fall. / ${dv.fuerza_publica.heridos} her.</strong>
    </div>
    <div class="victim-row">
      <span>Población Civil</span>
      <strong>${dv.civiles.fallecidos} fall. / ${dv.civiles.heridos} her.</strong>
    </div>
    <div class="victim-row">
      <span>Integrantes GAO / Ilegales</span>
      <strong>${dv.grupos_armados_ilegales.fallecidos} fall. / ${dv.grupos_armados_ilegales.heridos} her.</strong>
    </div>
  `;

  const topHtml = (est.por_departamento || [])
    .slice(0, 6)
    .map(([depto, cnt]) => `<span class="depto-chip">${escaparHtml(depto)}: ${cnt}</span>`)
    .join("");
  document.getElementById("top-deptos").innerHTML = topHtml;
}

function renderizarListaLateral() {
  const cont = document.getElementById("incident-list");
  if (ESTADO.incidentes.length === 0) {
    cont.innerHTML = `<p style="color:var(--text-muted);margin:4px 0;">No hay incidentes que coincidan con los filtros seleccionados.</p>`;
    return;
  }

  cont.innerHTML = ESTADO.incidentes
    .map((inc) => {
      const esOk = inc.estado_verificacion === "confirmado";
      const badgeClass = esOk ? "badge-ok" : "badge-warn";
      const badgeTxt = esOk ? `Confirmado (${contarFuentesEspecificas(inc)})` : "Sin confirmar";
      const activeClass = inc.id === ESTADO.incidenteActivoId ? "active" : "";
      return `
        <div class="incident-item ${activeClass}" data-id="${inc.id}">
          <div class="incident-item-top">
            <span class="badge ${badgeClass}">${badgeTxt}</span>
            <span style="font-size:10.5px;color:var(--text-muted);">${formatearFecha(inc.fecha_hora)}</span>
          </div>
          <div class="incident-item-title">${escaparHtml(inc.titulo)}</div>
          <div class="incident-item-meta">
            ${escaparHtml(inc.municipio)}, ${escaparHtml(inc.departamento)} • ${escaparHtml(inc.tipo_evento)}
          </div>
        </div>
      `;
    })
    .join("");

  cont.querySelectorAll(".incident-item").forEach((el) => {
    el.addEventListener("click", () => {
      const id = Number(el.dataset.id);
      abrirDetalleIncidente(id, true);
    });
  });
}

async function abrirDetalleIncidente(id, centrarMapa = false) {
  let inc = null;
  if (ESTADO.modoEstatico && ESTADO.bundleEstatico) {
    inc = ESTADO.bundleEstatico.incidentes.find((i) => i.id === id) || null;
  } else {
    const res = await fetch(`/api/incidentes/${id}`);
    if (res.ok) inc = await res.json();
  }
  if (!inc) return;

  ESTADO.incidenteActivoId = inc.id;
  renderizarListaLateral();

  if (centrarMapa && ESTADO.mapa) {
    const zoomDestino = Math.max(ESTADO.mapa.getZoom(), 11);
    ESTADO.mapa.flyTo([inc.latitud, inc.longitud], zoomDestino, { duration: 0.7 });
  }

  document.getElementById("det-codigo").textContent = `${inc.codigo_evento} • ${formatearFecha(inc.fecha_hora)}`;
  document.getElementById("det-titulo").textContent = inc.titulo;

  const esConfirmado = inc.estado_verificacion === "confirmado";
  const badgeVerif = esConfirmado
    ? `<span class="badge badge-ok">${escaparHtml(inc.etiqueta_verificacion)}</span>`
    : `<span class="badge badge-warn">${escaparHtml(inc.etiqueta_verificacion)}</span>`;

  const v = inc.victimas;
  const rt = inc.responsabilidad_territorial;

  const centrosHtml = (inc.centros_poblados_cercanos || [])
    .map(
      (c) => `
      <div class="victim-row">
        <span>${escaparHtml(c.nombre)} <small style="color:var(--text-muted)">(${escaparHtml(c.tipo)})</small></span>
        <strong>${c.distancia_km} km (${escaparHtml(c.rumbo)})</strong>
      </div>`
    )
    .join("");

  const fuentesHtml = (inc.fuentes || [])
    .map(
      (f) => `
      <div class="source-card">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:4px;">
          <span class="badge badge-info">${escaparHtml(f.etiqueta_categoria || f.categoria)}</span>
          <span style="font-size:11px;color:var(--text-muted);">${escaparHtml(f.fecha_publicacion || "")}</span>
        </div>
        <div><a href="${escaparHtml(f.url)}" target="_blank" rel="noopener noreferrer">${escaparHtml(f.nombre)}</a>
          ${f.enlace_especifico === false ? '<span class="badge badge-warn" title="Enlace a portada o sección: no cuenta como confirmación">Referencia genérica</span>' : ""}</div>
        <div style="font-size:11.5px;color:#cbd5e1;margin-top:3px;">${escaparHtml(f.titulo_nota || "")}</div>
      </div>`
    )
    .join("");

  const traslapeHtml = rt.traslape_competencias
    ? `<div class="overlap-box">
        <strong>Traslape de competencias (${escaparHtml(rt.nivel_traslape)}):</strong>
        ${escaparHtml((rt.instituciones_concurrentes || []).join(" + "))}<br/>
        <span>${escaparHtml(rt.analisis_traslape)}</span>
      </div>`
    : `<p style="font-size:12px;color:var(--text-muted);margin:6px 0 0;">Sin traslape institucional crítico reportado.</p>`;

  document.getElementById("detail-content").innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
      ${badgeVerif}
      <button class="btn btn-secondary" id="btn-zoom-vereda" type="button" style="padding:5px 10px;font-size:11px;">
        Acercar a nivel vereda/municipal
      </button>
    </div>

    <div class="detail-block">
      <h3>Ubicación y Hechos (Enfoque Neutral)</h3>
      <p style="margin:0 0 9px;line-height:1.45;">${escaparHtml(inc.descripcion_neutral)}</p>
      <div class="detail-kv">
        <span class="detail-k">Tipo de evento</span><span><strong>${escaparHtml(inc.tipo_evento)}</strong></span>
        <span class="detail-k">Departamento</span><span>${escaparHtml(inc.departamento)}</span>
        <span class="detail-k">Municipio</span><span>${escaparHtml(inc.municipio)}</span>
        <span class="detail-k">Vereda / Correg.</span><span>${escaparHtml(inc.vereda_corregimiento)}</span>
        <span class="detail-k">Coordenadas</span><span style="font-family:'JetBrains Mono',monospace;">${inc.latitud.toFixed(4)}, ${inc.longitud.toFixed(4)}</span>
      </div>
    </div>

    <div class="detail-block">
      <h3>Víctimas Registradas</h3>
      <table class="victims-table">
        <thead>
          <tr><th>Clasificación</th><th>Fallecidos</th><th>Heridos</th><th>Detalle</th></tr>
        </thead>
        <tbody>
          <tr>
            <td>Fuerza Pública</td>
            <td><strong>${v.fuerza_publica.fallecidos}</strong></td>
            <td><strong>${v.fuerza_publica.heridos}</strong></td>
            <td>${escaparHtml(v.fuerza_publica.detalle)}</td>
          </tr>
          <tr>
            <td>Civiles</td>
            <td><strong>${v.civiles.fallecidos}</strong></td>
            <td><strong>${v.civiles.heridos}</strong></td>
            <td>${escaparHtml(v.civiles.detalle)}</td>
          </tr>
          <tr>
            <td>Grupos Armados Ilegales</td>
            <td><strong>${v.grupos_armados_ilegales.fallecidos}</strong></td>
            <td><strong>${v.grupos_armados_ilegales.heridos}</strong></td>
            <td>${escaparHtml(v.grupos_armados_ilegales.detalle)}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="detail-block">
      <h3>Distancia a Centros Poblados Cercanos</h3>
      <div style="display:grid;gap:6px;">${centrosHtml}</div>
    </div>

    <div class="detail-block">
      <h3>Responsabilidad Territorial</h3>
      <div class="detail-kv">
        <span class="detail-k">División Militar</span><span>${escaparHtml(rt.division_militar)}</span>
        <span class="detail-k">Brigada / FT</span><span>${escaparHtml(rt.brigada_militar)}</span>
        <span class="detail-k">Batallón de área</span><span>${escaparHtml(rt.batallon_militar)}</span>
        <span class="detail-k">Armada / Fluvial</span><span>${escaparHtml(rt.fuerza_naval)}</span>
        <span class="detail-k">Comando Policía</span><span>${escaparHtml(rt.comando_policia)}</span>
        <span class="detail-k">Distrito Policía</span><span>${escaparHtml(rt.distrito_policia)}</span>
        <span class="detail-k">Estación / Subest.</span><span>${escaparHtml(rt.estacion_policia)}</span>
      </div>
      ${traslapeHtml}
    </div>

    <div class="detail-block">
      <h3>Fuentes Citadas y Trazabilidad (${inc.fuentes.length})</h3>
      ${fuentesHtml}
    </div>
  `;

  document.getElementById("btn-zoom-vereda").addEventListener("click", () => {
    cambiarVistaMovil("map");
    ESTADO.mapa.flyTo([inc.latitud, inc.longitud], 14, { duration: 0.7 });
  });

  document.getElementById("detail-drawer").classList.remove("hidden");
  if (window.innerWidth <= 1024) {
    cambiarVistaMovil("detail");
  }
  setTimeout(() => ESTADO.mapa.invalidateSize(), 150);
}

function actualizarEstadoSincronizacion(est) {
  if (!est) return;
  document.getElementById("lbl-ultima-actualizacion").textContent =
    `Última actualización: ${formatearFecha(est.ultima_actualizacion)}`;
  ESTADO.proximaActualizacionIso = est.proxima_actualizacion;
  actualizarCuentaRegresiva();
}

function actualizarCuentaRegresiva() {
  if (ESTADO.modoEstatico) return;
  const lbl = document.getElementById("lbl-proxima-actualizacion");
  if (!ESTADO.proximaActualizacionIso) {
    lbl.textContent = "Próximo ciclo automático: --";
    return;
  }
  const diffMs = new Date(ESTADO.proximaActualizacionIso).getTime() - Date.now();
  if (diffMs <= 0) {
    lbl.textContent = "Próximo ciclo automático: ejecutándose o en espera...";
    return;
  }
  const mins = Math.floor(diffMs / 60000);
  const segs = Math.floor((diffMs % 60000) / 1000);
  lbl.textContent = `Próximo ciclo automático en ${mins}m ${segs.toString().padStart(2, "0")}s`;
}

// Los endpoints de escritura exigen clave de API cuando el servidor la tiene configurada.
async function fetchEscritura(url, opciones = {}) {
  const cabeceras = { ...(opciones.headers || {}) };
  let clave = "";
  try {
    clave = sessionStorage.getItem("monitor_api_key") || "";
  } catch (e) {
    /* almacenamiento no disponible */
  }
  if (clave) cabeceras["X-API-Key"] = clave;
  let res = await fetch(url, { ...opciones, headers: cabeceras });
  if (res.status === 401) {
    const nueva = window.prompt("Esta acción requiere la clave de API del administrador:");
    if (nueva) {
      try {
        sessionStorage.setItem("monitor_api_key", nueva);
      } catch (e) {
        /* sin almacenamiento */
      }
      cabeceras["X-API-Key"] = nueva;
      res = await fetch(url, { ...opciones, headers: cabeceras });
    }
  }
  return res;
}

async function ejecutarActualizacionManual() {
  if (ESTADO.modoEstatico) return;
  const btn = document.getElementById("btn-actualizar-ahora");
  btn.disabled = true;
  btn.textContent = "Consultando fuentes...";
  try {
    const res = await fetchEscritura("/api/actualizar", { method: "POST" });
    const data = await res.json();
    if (!res.ok) {
      window.alert(data.error || "No se pudo actualizar las fuentes.");
      return;
    }
    actualizarEstadoSincronizacion(data.estado);
    await cargarIncidentes();
  } finally {
    btn.disabled = false;
    btn.textContent = "Actualizar fuentes ahora";
  }
}

async function cargarContenidoAuditoria() {
  let politica, estado;
  if (ESTADO.modoEstatico && ESTADO.bundleEstatico) {
    politica = ESTADO.bundleEstatico.politica_fuentes;
    estado = ESTADO.bundleEstatico.estado;
  } else {
    const [resPol, resEst] = await Promise.all([
      fetch("/api/politica-fuentes"),
      fetch("/api/estado"),
    ]);
    politica = await resPol.json();
    estado = await resEst.json();
  }

  const renderLista = (titulo, items) => `
    <div class="detail-block">
      <h3>${titulo}</h3>
      ${items
        .map(
          (f) => `<div style="display:flex;justify-content:space-between;padding:4px 0;border-bottom:1px solid var(--border);font-size:12px;">
            <span>${escaparHtml(f.nombre)}</span>
            <code style="color:var(--accent);">${escaparHtml(f.dominio)}</code>
          </div>`
        )
        .join("")}
    </div>`;

  const fa = politica.fuentes_autorizadas;
  document.getElementById("tab-politica").innerHTML = `
    <p style="margin-top:0;color:#cbd5e1;"><strong>Regla de verificación cruzada:</strong> ${escaparHtml(politica.regla_cruce)}</p>
    <div class="policy-grid">
      ${renderLista("Nivel 1: Comunicados Oficiales", fa.oficial)}
      ${renderLista("Nivel 2: Organismos Internacionales y DD. HH.", fa.ddhh_internacional)}
      ${renderLista("Nivel 3: Prensa Tradicional", fa.prensa_tradicional)}
    </div>
    <div class="detail-block" style="margin-top:12px;">
      <h3>Dominios Bloqueados (Cero Tolerancia)</h3>
      <div style="display:flex;flex-wrap:wrap;gap:6px;">
        ${politica.dominios_excluidos
          .map((d) => `<span class="badge badge-warn">${escaparHtml(d.dominio)}: ${escaparHtml(d.motivo)}</span>`)
          .join("")}
      </div>
    </div>
  `;

  const audHtml = (estado.auditoria || [])
    .map(
      (a) => `
      <div class="source-card">
        <div style="display:flex;justify-content:space-between;">
          <strong>Modo: ${escaparHtml(a.modo)}</strong>
          <span style="color:var(--text-muted);font-size:11px;">${formatearFecha(a.fecha_ejecucion)}</span>
        </div>
        <div style="font-size:11.5px;margin-top:4px;">
          Fuentes consultadas: ${a.fuentes_consultadas} |
          Nuevos: ${a.eventos_nuevos} |
          Cruzados/Confirmados: ${a.eventos_actualizados_cruce} |
          Rechazados: ${a.reportes_rechazados}
        </div>
      </div>`
    )
    .join("");

  const recHtml = (estado.rechazos_recientes || []).length
    ? estado.rechazos_recientes
        .map(
          (r) => `
        <div class="source-card" style="border-color:rgba(239,68,68,0.45);">
          <div style="display:flex;justify-content:space-between;">
            <strong style="color:#fca5a5;">Bloqueado: ${escaparHtml(r.dominio || r.url)}</strong>
            <span style="font-size:11px;color:var(--text-muted);">${formatearFecha(r.fecha)}</span>
          </div>
          <div style="font-size:11.5px;margin-top:3px;">${escaparHtml(r.motivo)}</div>
          <div style="font-size:11px;color:var(--text-muted);margin-top:2px;">Titular descartado: ${escaparHtml(r.titulo_descartado)}</div>
        </div>`
        )
        .join("")
    : `<p style="color:var(--text-muted);">No hay rechazos registrados recientemente.</p>`;

  document.getElementById("tab-historial").innerHTML = `
    <div class="detail-block" style="margin-bottom:12px;">
      <h3>Ciclos de Actualización Recientes</h3>
      ${audHtml}
    </div>
    <div class="detail-block">
      <h3>Auditoría de Fuentes Rechazadas</h3>
      ${recHtml}
    </div>
  `;
}

function enlazarEventosUI() {
  // Navegación móvil
  document.querySelectorAll(".mobile-tab").forEach((btn) => {
    btn.addEventListener("click", () => cambiarVistaMovil(btn.dataset.view));
  });

  document.getElementById("btn-centrar-colombia").addEventListener("click", () => {
    ESTADO.mapa.fitBounds(COLOMBIA_BOUNDS, { padding: [14, 14] });
  });

  // Capas
  document.getElementById("layer-deptos").addEventListener("change", (e) => {
    if (e.target.checked) ESTADO.mapa.addLayer(ESTADO.capaDepartamentos);
    else ESTADO.mapa.removeLayer(ESTADO.capaDepartamentos);
  });

  document.getElementById("layer-mpios").addEventListener("change", actualizarVisibilidadPorZoom);

  document.getElementById("layer-markers").addEventListener("change", (e) => {
    if (e.target.checked) ESTADO.mapa.addLayer(ESTADO.capaMarcadores);
    else ESTADO.mapa.removeLayer(ESTADO.capaMarcadores);
  });

  document.getElementById("layer-heat").addEventListener("change", (e) => {
    if (!ESTADO.capaCalor) return;
    if (e.target.checked) ESTADO.mapa.addLayer(ESTADO.capaCalor);
    else ESTADO.mapa.removeLayer(ESTADO.capaCalor);
  });

  document.getElementById("layer-coca").addEventListener("change", async (e) => {
    const panel = document.getElementById("coca-panel");
    if (e.target.checked) {
      await asegurarCapaCoca();
      ESTADO.mapa.addLayer(ESTADO.capaCoca);
      renderizarPanelCoca();
      panel.hidden = false;
    } else {
      ESTADO.mapa.removeLayer(ESTADO.capaCoca);
      panel.hidden = true;
    }
  });

  document.getElementById("layer-incaut").addEventListener("change", async (e) => {
    const panel = document.getElementById("incaut-panel");
    if (e.target.checked) {
      await asegurarCapaIncaut();
      ESTADO.mapa.addLayer(ESTADO.capaIncaut);
      renderizarPanelIncaut();
      panel.hidden = false;
    } else {
      ESTADO.mapa.removeLayer(ESTADO.capaIncaut);
      panel.hidden = true;
    }
  });

  document.getElementById("layer-oficial").addEventListener("change", async (e) => {
    const panel = document.getElementById("oficial-panel");
    if (e.target.checked) {
      await asegurarCapaOficial();
      ESTADO.mapa.addLayer(ESTADO.capaOficial);
      renderizarPanelOficial();
      panel.hidden = false;
    } else {
      ESTADO.mapa.removeLayer(ESTADO.capaOficial);
      panel.hidden = true;
    }
  });

  document.getElementById("layer-jurisdiction").addEventListener("change", (e) => {
    if (e.target.checked) ESTADO.mapa.addLayer(ESTADO.capaJurisdicciones);
    else ESTADO.mapa.removeLayer(ESTADO.capaJurisdicciones);
  });

  document.getElementById("layer-centers").addEventListener("change", (e) => {
    if (e.target.checked) ESTADO.mapa.addLayer(ESTADO.capaCentros);
    else ESTADO.mapa.removeLayer(ESTADO.capaCentros);
  });

  document.getElementById("select-basemap").addEventListener("change", (e) => {
    const nueva = ESTADO.capasBase[e.target.value];
    if (!nueva) return;
    if (ESTADO.capaBaseActual) ESTADO.mapa.removeLayer(ESTADO.capaBaseActual);
    ESTADO.capaBaseActual = nueva.addTo(ESTADO.mapa);
  });

  // Filtros
  [
    "filter-depto",
    "filter-tipo",
    "filter-victima",
    "filter-verificacion",
    "filter-desde",
    "filter-hasta",
  ].forEach((id) => {
    document.getElementById(id).addEventListener("change", cargarIncidentes);
  });

  let timerBusqueda = null;
  document.getElementById("filter-q").addEventListener("input", () => {
    clearTimeout(timerBusqueda);
    timerBusqueda = setTimeout(cargarIncidentes, 250);
  });

  document.getElementById("btn-limpiar-filtros").addEventListener("click", () => {
    document.getElementById("filter-q").value = "";
    document.getElementById("filter-depto").value = "Todos";
    document.getElementById("filter-tipo").value = "Todos";
    document.getElementById("filter-victima").value = "Todos";
    document.getElementById("filter-verificacion").value = "Todos";
    document.getElementById("filter-desde").value = "";
    document.getElementById("filter-hasta").value = "";
    ESTADO.mapa.fitBounds(COLOMBIA_BOUNDS, { padding: [14, 14] });
    cargarIncidentes();
  });

  document.getElementById("btn-cerrar-detalle").addEventListener("click", () => {
    document.getElementById("detail-drawer").classList.add("hidden");
    ESTADO.incidenteActivoId = null;
    renderizarListaLateral();
    if (window.innerWidth <= 1024) {
      cambiarVistaMovil("map");
    }
    setTimeout(() => ESTADO.mapa.invalidateSize(), 150);
  });

  document.getElementById("btn-actualizar-ahora").addEventListener("click", ejecutarActualizacionManual);

  // Modal Auditoría
  document.getElementById("btn-abrir-auditoria").addEventListener("click", async () => {
    await cargarContenidoAuditoria();
    document.getElementById("audit-modal").classList.remove("hidden");
  });

  document.getElementById("btn-cerrar-auditoria").addEventListener("click", () => {
    document.getElementById("audit-modal").classList.add("hidden");
  });

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-pane").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(btn.dataset.tab).classList.add("active");
    });
  });

  document.getElementById("btn-rellenar-social").addEventListener("click", () => {
    document.getElementById("ing-url1").value = "https://x.com/cuenta_anonima/status/123456";
    document.getElementById("ing-url2").value = "";
  });

  document.getElementById("form-ingesta-prueba").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fb = document.getElementById("ingesta-feedback");
    fb.classList.remove("hidden", "ok", "err");

    if (ESTADO.modoEstatico) {
      fb.classList.add("err");
      fb.innerHTML = "Esta función requiere el servidor Python activo (ej. Render o ejecución local). En GitHub Pages el visor opera en modo consulta estática.";
      return;
    }

    const fuentes = [{ url: document.getElementById("ing-url1").value.trim() }];
    const url2 = document.getElementById("ing-url2").value.trim();
    if (url2) fuentes.push({ url: url2 });

    const payload = {
      titulo: document.getElementById("ing-titulo").value.trim(),
      tipo_evento: document.getElementById("ing-tipo").value,
      departamento: document.getElementById("ing-depto").value.trim(),
      municipio: document.getElementById("ing-muni").value.trim(),
      vereda_corregimiento: document.getElementById("ing-vereda").value.trim(),
      fecha_hora: document.getElementById("ing-fecha").value.trim(),
      latitud: Number(document.getElementById("ing-lat").value),
      longitud: Number(document.getElementById("ing-lon").value),
      descripcion_neutral: document.getElementById("ing-desc").value.trim(),
      origen_registro: "reporte_manual_verificado",
      fuentes,
      victimas: {
        fuerza_publica: { fallecidos: 0, heridos: 0, detalle: "Sin reporte de bajas" },
        civiles: { fallecidos: 0, heridos: 0, detalle: "Sin reporte de civiles afectados" },
        grupos_armados_ilegales: { fallecidos: 0, heridos: 0, detalle: "Sin reporte" },
      },
    };

    const res = await fetchEscritura("/api/incidentes/ingestar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();

    if (data.aceptado) {
      fb.classList.add("ok");
      fb.innerHTML = `<strong>Procesado (${escaparHtml(data.accion)}):</strong> Estado de verificación = <code>${escaparHtml(data.estado_verificacion)}</code>.`;
      await cargarIncidentes();
      await cargarContenidoAuditoria();
    } else {
      fb.classList.add("err");
      fb.innerHTML = `<strong>Rechazado por política de calidad:</strong> ${escaparHtml(data.motivo || data.error || "Reporte inválido")}`;
      await cargarContenidoAuditoria();
    }
  });
}

// Alto del encabezado + pestañas: el mapa ocupa el resto de la pantalla del celular.
function ajustarAlturaMovil() {
  const alto = (sel) => {
    const el = document.querySelector(sel);
    return el ? el.getBoundingClientRect().height : 0;
  };
  const total = alto(".topbar") + alto(".mobile-tabs");
  document.documentElement.style.setProperty("--chrome-h", `${Math.ceil(total)}px`);
  if (window.ESTADO_MAPA_LISTO && ESTADO.mapa) ESTADO.mapa.invalidateSize();
}

document.addEventListener("DOMContentLoaded", async () => {
  ajustarAlturaMovil();
  window.addEventListener("resize", ajustarAlturaMovil);
  if (window.ResizeObserver) {
    const ro = new ResizeObserver(ajustarAlturaMovil);
    document.querySelectorAll(".topbar, .mobile-tabs").forEach((el) => ro.observe(el));
  }
  window.addEventListener("orientationchange", () => setTimeout(ajustarAlturaMovil, 250));
  if (typeof L === "undefined") {
    document.getElementById("map").innerHTML =
      '<div style="padding:24px;color:#0f172a;font-size:14px;line-height:1.5;">' +
      "<strong>No se pudo cargar el mapa.</strong><br/>Revisa tu conexión y recarga la página. " +
      "Si usas un bloqueador de contenido o el navegador de otra aplicación, abre el enlace en Chrome o Safari.</div>";
    return;
  }
  inicializarMapa();
  window.ESTADO_MAPA_LISTO = true;
  enlazarEventosUI();
  await inicializarDatosBase();
  await cargarIncidentes();

  setInterval(() => {
    if (!ESTADO.modoEstatico) cargarIncidentes();
  }, 60000);
  // Modo estático (Pages): vuelve a leer el paquete publicado cada 10 minutos
  setInterval(async () => {
    if (!ESTADO.modoEstatico) return;
    try {
      const res = await fetch(`data/static_bundle.json?t=${Date.now()}`, { cache: "no-store" });
      if (!res.ok) return;
      ESTADO.bundleEstatico = await res.json();
      await cargarIncidentes();
    } catch (e) {
      /* sin conexión: se conserva la última versión */
    }
  }, 600000);
  setInterval(actualizarCuentaRegresiva, 1000);
});
