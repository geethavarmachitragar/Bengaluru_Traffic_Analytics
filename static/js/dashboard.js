const SECTION_META = {
  overview: ["Traffic Overview Dashboard", "Comprehensive city-wide traffic volume, speed, and congestion indicators"],
  locations: ["Location-Based Traffic Analysis", "Compare Bengaluru areas and major road intersections"],
  peaks: ["Peak Traffic Period Analysis", "Day-of-week patterns, weekday vs. weekend comparisons, and peak volume days"],
  trends: ["Daily, Weekly & Monthly Trends", "Temporal trajectories of traffic volume, speed, and congestion"],
  congestion: ["Congestion Analysis", "Severity breakdown, volume-speed dynamics, and incident impact"],
  transportation: ["Transportation & Environmental Indicators", "Public transport, parking, pedestrians, signal compliance, weather & roadwork"],
  "map-view": ["Interactive Bengaluru Traffic Map", "OpenStreetMap corridors with colour-coded congestion markers and heatmap"],
  "street-view": ["Street-Level Road Imagery", "Real-world road views powered by Mapillary Graph API v4"],
  reports: ["Reports & Downloadable Insights", "Export filtered datasets and formatted analytical summaries"]
};

const PLOTLY_CONFIG = { responsive: true, displayModeBar: false };
const BASE_LAYOUT = {
  font: { family: "Inter, sans-serif", size: 12, color: "#334155" },
  paper_bgcolor: "rgba(0,0,0,0)",
  plot_bgcolor: "rgba(0,0,0,0)",
  margin: { t: 25, r: 25, b: 55, l: 55 },
};

let activeSection = "overview";
let trendGranularity = "monthly";
let trendsCache = null;
let mapInstance = null;
let markersLayer = null;
let heatLayer = null;
let mapMarkersData = [];

function getFilterParams() {
  const params = new URLSearchParams();
  const s = document.getElementById("filterStartDate").value;
  const e = document.getElementById("filterEndDate").value;
  const area = document.getElementById("filterArea").value;
  const road = document.getElementById("filterRoad").value;
  const weather = document.getElementById("filterWeather").value;
  const roadwork = document.getElementById("filterRoadwork").value;
  if (s) params.set("start_date", s);
  if (e) params.set("end_date", e);
  if (area && area !== "All") params.set("area", area);
  if (road && road !== "All") params.set("road", road);
  if (weather && weather !== "All") params.set("weather", weather);
  if (roadwork && roadwork !== "All") params.set("roadwork", roadwork);
  return params.toString();
}

async function fetchJson(endpoint) {
  const qs = getFilterParams();
  const url = qs ? `${endpoint}?${qs}` : endpoint;
  const res = await fetch(url);
  return res.json();
}

function updateReportLinks() {
  const qs = getFilterParams();
  const suffix = qs ? `?${qs}` : "";
  document.getElementById("downloadCsvBtn").href = `/api/report/csv${suffix}`;
  document.getElementById("downloadMdBtn").href = `/api/report/markdown${suffix}`;
}

async function initFilters() {
  const data = await (await fetch("/api/filters")).json();
  document.getElementById("filterStartDate").value = data.date_min;
  document.getElementById("filterStartDate").min = data.date_min;
  document.getElementById("filterStartDate").max = data.date_max;
  document.getElementById("filterEndDate").value = data.date_max;
  document.getElementById("filterEndDate").min = data.date_min;
  document.getElementById("filterEndDate").max = data.date_max;

  const populate = (id, items, defaultLabel) => {
    const sel = document.getElementById(id);
    sel.innerHTML = `<option value="All">${defaultLabel}</option>`;
    items.forEach((v) => {
      const opt = document.createElement("option");
      opt.value = v;
      opt.textContent = v;
      sel.appendChild(opt);
    });
  };
  populate("filterArea", data.areas, "All Areas");
  populate("filterRoad", data.roads, "All Roads");
  populate("filterWeather", data.weathers, "All Weather");
  populate("filterRoadwork", data.roadworks, "All");
}

async function loadOverview() {
  const data = await fetchJson("/api/overview");
  if (data.empty) {
    document.getElementById("recordBadge").textContent = "0 records matched";
    return;
  }
  const k = data.kpis;
  document.getElementById("recordBadge").textContent = `${k.total_records.toLocaleString()} records`;
  document.getElementById("kpiAvgVolume").textContent = Math.round(k.avg_volume).toLocaleString();
  document.getElementById("kpiMaxVolume").textContent = `Peak Day: ${k.max_volume.toLocaleString()}`;
  document.getElementById("kpiAvgSpeed").textContent = `${k.avg_speed} km/h`;
  document.getElementById("kpiAvgCongestion").textContent = `${k.avg_congestion}%`;
  document.getElementById("kpiAvgTTI").textContent = `Travel Time Index: ${k.avg_tti}`;
  document.getElementById("kpiTotalIncidents").textContent = k.total_incidents.toLocaleString();
  document.getElementById("kpiCapacityUtil").textContent = `Capacity Util: ${k.avg_capacity_util}%`;

  const areas = data.area_summary;
  Plotly.newPlot("chartOverviewArea", [
    {
      x: areas.map((a) => a["Area Name"]),
      y: areas.map((a) => a.avg_volume),
      type: "bar",
      name: "Avg Volume",
      marker: { color: "#4f46e5", borderRadius: 6 },
    },
    {
      x: areas.map((a) => a["Area Name"]),
      y: areas.map((a) => a.avg_congestion),
      type: "scatter",
      mode: "lines+markers",
      name: "Avg Congestion (%)",
      yaxis: "y2",
      line: { color: "#f43f5e", width: 3 },
    },
  ], {
    ...BASE_LAYOUT,
    yaxis: { title: "Avg Traffic Volume" },
    yaxis2: { title: "Congestion (%)", overlaying: "y", side: "right", range: [0, 110] },
    legend: { orientation: "h", y: 1.12 },
  }, PLOTLY_CONFIG);

  const roads = data.top_roads.slice().reverse();
  Plotly.newPlot("chartOverviewRoads", [{
    y: roads.map((r) => `${r["Road/Intersection Name"]} (${r["Area Name"]})`),
    x: roads.map((r) => r.avg_volume),
    type: "bar",
    orientation: "h",
    marker: { color: roads.map((r) => r.avg_congestion), colorscale: "YlOrRd", showscale: true },
  }], {
    ...BASE_LAYOUT,
    margin: { t: 20, r: 30, b: 45, l: 190 },
    xaxis: { title: "Avg Daily Traffic Volume" },
  }, PLOTLY_CONFIG);

  const list = document.getElementById("overviewInsights");
  list.innerHTML = data.insights.map((txt) => `<li>${txt}</li>`).join("");
}

async function loadLocations() {
  const data = await fetchJson("/api/locations");
  if (data.empty) return;
  const areas = data.area_stats;
  Plotly.newPlot("chartLocationArea", [
    { x: areas.map((a) => a["Area Name"]), y: areas.map((a) => a.avg_speed), name: "Avg Speed (km/h)", type: "bar", marker: { color: "#06b6d4" } },
    { x: areas.map((a) => a["Area Name"]), y: areas.map((a) => a.avg_congestion), name: "Avg Congestion (%)", type: "bar", marker: { color: "#f97316" } },
  ], { ...BASE_LAYOUT, barmode: "group", legend: { orientation: "h", y: 1.12 } }, PLOTLY_CONFIG);

  const roads = data.road_stats;
  Plotly.newPlot("chartLocationRoads", [{
    x: roads.map((r) => r["Road/Intersection Name"]),
    y: roads.map((r) => r.avg_congestion),
    type: "bar",
    marker: { color: roads.map((r) => r.avg_congestion), colorscale: "Portland" },
  }], { ...BASE_LAYOUT, margin: { t: 20, r: 20, b: 105, l: 55 }, yaxis: { title: "Avg Congestion (%)" } }, PLOTLY_CONFIG);

  const tbody = document.querySelector("#locationTable tbody");
  tbody.innerHTML = roads.map((r) => `
    <tr>
      <td><strong>${r["Area Name"]}</strong></td>
      <td>${r["Road/Intersection Name"]}</td>
      <td>${r.records.toLocaleString()}</td>
      <td>${Math.round(r.avg_volume).toLocaleString()}</td>
      <td>${r.avg_speed}</td>
      <td>${r.avg_congestion}%</td>
      <td>${r.avg_tti}</td>
      <td>${r.total_incidents.toLocaleString()}</td>
    </tr>
  `).join("");
}

async function loadPeaks() {
  const data = await fetchJson("/api/peaks");
  if (data.empty) return;
  document.getElementById("peakGranularityNote").textContent = data.granularity_note;

  const dow = data.dow_stats;
  Plotly.newPlot("chartPeakDow", [
    { x: dow.map((d) => d.Day_of_Week), y: dow.map((d) => d.avg_volume), type: "bar", name: "Avg Volume", marker: { color: "#6366f1" } },
    { x: dow.map((d) => d.Day_of_Week), y: dow.map((d) => d.avg_congestion), type: "scatter", mode: "lines+markers", name: "Avg Congestion (%)", yaxis: "y2", line: { color: "#e11d48", width: 3 } },
  ], {
    ...BASE_LAYOUT,
    yaxis: { title: "Avg Volume" },
    yaxis2: { title: "Congestion (%)", overlaying: "y", side: "right", range: [0, 110] },
    legend: { orientation: "h", y: 1.12 },
  }, PLOTLY_CONFIG);

  const dt = data.day_type_stats;
  Plotly.newPlot("chartPeakDayType", [
    { x: dt.map((d) => d.Day_Type), y: dt.map((d) => d.avg_volume), name: "Avg Volume", type: "bar", marker: { color: "#0ea5e9" } },
    { x: dt.map((d) => d.Day_Type), y: dt.map((d) => d.avg_congestion * 300), name: "Congestion (scaled)", type: "bar", marker: { color: "#f59e0b" }, hovertext: dt.map((d) => `${d.avg_congestion}%`) },
  ], { ...BASE_LAYOUT, barmode: "group", legend: { orientation: "h", y: 1.12 } }, PLOTLY_CONFIG);

  const tbody = document.querySelector("#peakDaysTable tbody");
  tbody.innerHTML = data.top_peak_days.map((r) => `
    <tr>
      <td>${r.Date}</td>
      <td>${r["Area Name"]}</td>
      <td>${r["Road/Intersection Name"]}</td>
      <td><strong>${r["Traffic Volume"].toLocaleString()}</strong></td>
      <td>${r["Average Speed"].toFixed(1)}</td>
      <td>${r["Congestion Level"].toFixed(1)}%</td>
      <td>${r["Weather Conditions"]}</td>
    </tr>
  `).join("");
}

function renderTrendsChart() {
  if (!trendsCache || trendsCache.empty) return;
  const rows = trendsCache[trendGranularity];
  const xKey = trendGranularity === "monthly" ? "Year_Month" : (trendGranularity === "weekly" ? "Week" : "Date");
  Plotly.newPlot("chartTrendsMain", [
    { x: rows.map((r) => r[xKey]), y: rows.map((r) => r.avg_volume), name: "Avg Volume", type: "scatter", mode: "lines", fill: "tozeroy", line: { color: "#4f46e5", width: 2.2 } },
    { x: rows.map((r) => r[xKey]), y: rows.map((r) => r.avg_congestion), name: "Avg Congestion (%)", yaxis: "y2", type: "scatter", mode: "lines", line: { color: "#f43f5e", width: 2 } },
  ], {
    ...BASE_LAYOUT,
    yaxis: { title: "Traffic Volume" },
    yaxis2: { title: "Congestion (%)", overlaying: "y", side: "right", range: [0, 110] },
    legend: { orientation: "h", y: 1.1 },
  }, PLOTLY_CONFIG);

  const m = trendsCache.monthly;
  Plotly.newPlot("chartTrendsSpeed", [{
    x: m.map((r) => r.Year_Month),
    y: m.map((r) => r.avg_speed),
    type: "scatter",
    mode: "lines+markers",
    line: { color: "#059669", width: 2.5 },
  }], { ...BASE_LAYOUT, yaxis: { title: "Avg Speed (km/h)" } }, PLOTLY_CONFIG);
}

async function loadTrends() {
  trendsCache = await fetchJson("/api/trends");
  renderTrendsChart();
}

async function loadCongestion() {
  const data = await fetchJson("/api/congestion");
  if (data.empty) return;
  const cats = data.category_counts;
  Plotly.newPlot("chartCongestionPie", [{
    labels: cats.map((c) => c.category),
    values: cats.map((c) => c.count),
    type: "pie",
    hole: 0.45,
    marker: { colors: ["#22c55e", "#eab308", "#f97316", "#ef4444"] },
  }], { ...BASE_LAYOUT }, PLOTLY_CONFIG);

  const inc = data.incident_impact;
  Plotly.newPlot("chartCongestionIncidents", [{
    x: inc.map((i) => i["Incident Reports"]),
    y: inc.map((i) => i.avg_congestion),
    type: "bar",
    marker: { color: "#e11d48" },
  }], { ...BASE_LAYOUT, xaxis: { title: "Incident Reports Count" }, yaxis: { title: "Avg Congestion (%)" } }, PLOTLY_CONFIG);

  const pts = data.scatter_points;
  Plotly.newPlot("chartCongestionScatter", [{
    x: pts.map((p) => p["Traffic Volume"]),
    y: pts.map((p) => p["Average Speed"]),
    text: pts.map((p) => `${p["Road/Intersection Name"]} (${p["Area Name"]})<br>Congestion: ${p["Congestion Level"]}%`),
    mode: "markers",
    type: "scatter",
    marker: {
      size: 7,
      opacity: 0.72,
      color: pts.map((p) => p["Congestion Level"]),
      colorscale: "Turbo",
      showscale: true,
      colorbar: { title: "Congestion %" },
    },
  }], { ...BASE_LAYOUT, xaxis: { title: "Traffic Volume" }, yaxis: { title: "Average Speed (km/h)" } }, PLOTLY_CONFIG);
}

async function loadTransportation() {
  const data = await fetchJson("/api/transportation");
  if (data.empty) return;
  const t = data.area_transport;
  Plotly.newPlot("chartTransportArea", [
    { x: t.map((r) => r["Area Name"]), y: t.map((r) => r.public_transport), name: "Public Transport (%)", type: "bar", marker: { color: "#6366f1" } },
    { x: t.map((r) => r["Area Name"]), y: t.map((r) => r.parking_usage), name: "Parking Usage (%)", type: "bar", marker: { color: "#06b6d4" } },
    { x: t.map((r) => r["Area Name"]), y: t.map((r) => r.signal_compliance), name: "Signal Compliance (%)", type: "bar", marker: { color: "#10b981" } },
  ], { ...BASE_LAYOUT, barmode: "group", legend: { orientation: "h", y: 1.15 } }, PLOTLY_CONFIG);

  const w = data.weather_stats;
  Plotly.newPlot("chartTransportWeather", [
    { x: w.map((r) => r["Weather Conditions"]), y: w.map((r) => r.avg_speed), name: "Avg Speed (km/h)", type: "bar", marker: { color: "#0ea5e9" } },
    { x: w.map((r) => r["Weather Conditions"]), y: w.map((r) => r.avg_congestion), name: "Avg Congestion (%)", type: "bar", marker: { color: "#f97316" } },
  ], { ...BASE_LAYOUT, barmode: "group", legend: { orientation: "h", y: 1.12 } }, PLOTLY_CONFIG);

  const rw = data.roadwork_stats;
  Plotly.newPlot("chartTransportRoadwork", [
    { x: rw.map((r) => `Roadwork: ${r["Roadwork and Construction Activity"]}`), y: rw.map((r) => r.avg_congestion), name: "Avg Congestion (%)", type: "bar", marker: { color: "#e11d48" } },
    { x: rw.map((r) => `Roadwork: ${r["Roadwork and Construction Activity"]}`), y: rw.map((r) => r.avg_speed), name: "Avg Speed (km/h)", type: "bar", marker: { color: "#14b8a6" } },
  ], { ...BASE_LAYOUT, barmode: "group", legend: { orientation: "h", y: 1.12 } }, PLOTLY_CONFIG);
}

function showSelectedLocation(m) {
  const box = document.getElementById("mapSelectedDetails");
  box.innerHTML = `
    <h4 style="margin-bottom:0.2rem;">${m["Road/Intersection Name"]}</h4>
    <p class="muted" style="margin-bottom:0.8rem;">${m["Area Name"]} &bull; <strong style="color:${m.color}">${m.severity} Congestion</strong></p>
    <div class="stat-row"><span>Records</span><strong>${m.records.toLocaleString()}</strong></div>
    <div class="stat-row"><span>Avg Daily Volume</span><strong>${Math.round(m.avg_volume).toLocaleString()}</strong></div>
    <div class="stat-row"><span>Avg Speed</span><strong>${m.avg_speed} km/h</strong></div>
    <div class="stat-row"><span>Avg Congestion</span><strong>${m.avg_congestion}%</strong></div>
    <div class="stat-row"><span>Travel Time Index</span><strong>${m.avg_tti}</strong></div>
    <div class="stat-row"><span>Capacity Utilization</span><strong>${m.avg_capacity}%</strong></div>
    <div class="stat-row"><span>Public Transport Usage</span><strong>${m.public_transport}%</strong></div>
    <div class="stat-row"><span>Total Incidents</span><strong>${m.total_incidents.toLocaleString()}</strong></div>
    <button class="btn btn-primary" style="width:100%;margin-top:1rem;" onclick="openStreetImageryFor(${m.Latitude}, ${m.Longitude}, '${m["Road/Intersection Name"]}')">
      View Street-Level Imagery
    </button>
  `;
}

async function loadMap() {
  const data = await fetchJson("/api/map");
  mapMarkersData = data.markers || [];
  populateStreetLocationSelect(mapMarkersData);

  if (!mapInstance) {
    mapInstance = L.map("bengaluruMap").setView([data.center.lat, data.center.lng], 12);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(mapInstance);
    markersLayer = L.layerGroup().addTo(mapInstance);
  }

  markersLayer.clearLayers();
  if (heatLayer) {
    mapInstance.removeLayer(heatLayer);
    heatLayer = null;
  }

  mapMarkersData.forEach((m) => {
    const marker = L.circleMarker([m.Latitude, m.Longitude], {
      radius: 10,
      fillColor: m.color,
      color: "#0f172a",
      weight: 1.5,
      opacity: 1,
      fillOpacity: 0.88,
    });
    marker.bindPopup(`
      <strong>${m["Road/Intersection Name"]}</strong><br/>
      Area: ${m["Area Name"]}<br/>
      Avg Volume: ${Math.round(m.avg_volume).toLocaleString()}<br/>
      Avg Congestion: ${m.avg_congestion}% (${m.severity})
    `);
    marker.on("click", () => showSelectedLocation(m));
    marker.addTo(markersLayer);
  });

  if (data.heatmap.length && document.getElementById("toggleHeatmap").checked) {
    heatLayer = L.heatLayer(data.heatmap, { radius: 34, blur: 22, maxZoom: 15 }).addTo(mapInstance);
  }
  setTimeout(() => mapInstance.invalidateSize(), 150);
}

function populateStreetLocationSelect(markers) {
  const sel = document.getElementById("streetLocationSelect");
  if (!markers.length) return;
  const current = sel.value;
  sel.innerHTML = markers.map((m) =>
    `<option value="${m.Latitude},${m.Longitude}">${m["Road/Intersection Name"]} (${m["Area Name"]})</option>`
  ).join("");
  if (current) sel.value = current;
}

async function fetchStreetImagery(lat, lng, label = "") {
  const statusBox = document.getElementById("streetImageryStatus");
  const gallery = document.getElementById("streetImageryGallery");
  statusBox.textContent = `Querying Mapillary street-level imagery${label ? " near " + label : ""}...`;
  gallery.innerHTML = "";

  const res = await fetch(`/api/street-imagery?lat=${lat}&lng=${lng}`);
  const data = await res.json();

  if (data.status === "ok" && data.images.length) {
    statusBox.innerHTML = `${data.message} <a href="${data.mapillary_web_url}" target="_blank" rel="noopener">Open in Mapillary App &rarr;</a>`;
    gallery.innerHTML = data.images.map((img) => `
      <div class="imagery-card">
        <a href="${img.thumb_2048_url || img.thumb_1024_url}" target="_blank" rel="noopener">
          <img src="${img.thumb_1024_url}" alt="Mapillary street view ${img.id}" loading="lazy" />
        </a>
        <div class="imagery-meta">
          ID: ${img.id}<br/>
          Compass: ${img.compass_angle != null ? Math.round(img.compass_angle) + "&deg;" : "N/A"}
        </div>
      </div>
    `).join("");
  } else {
    statusBox.innerHTML = `
      <strong>${data.message}</strong><br/>
      <a class="btn btn-primary" style="margin-top:0.6rem;" href="${data.mapillary_web_url}" target="_blank" rel="noopener">
        Open Coordinates on Mapillary Web Viewer
      </a>
    `;
  }
}

window.openStreetImageryFor = function (lat, lng, label) {
  switchSection("street-view");
  const sel = document.getElementById("streetLocationSelect");
  sel.value = `${lat},${lng}`;
  fetchStreetImagery(lat, lng, label);
};

async function loadReportsSummary() {
  const data = await (await fetch("/api/eda-summary")).json();
  const box = document.getElementById("edaSummaryBox");
  if (data.error) {
    box.innerHTML = "<p class='muted'>EDA summary unavailable.</p>";
    return;
  }
  box.innerHTML = `
    <div class="eda-stat"><span>Raw Records</span><strong>${data.raw_rows.toLocaleString()}</strong></div>
    <div class="eda-stat"><span>Cleaned Records</span><strong>${data.cleaned_rows.toLocaleString()}</strong></div>
    <div class="eda-stat"><span>Missing Values</span><strong>${data.missing_values_after}</strong></div>
    <div class="eda-stat"><span>Duplicates Removed</span><strong>${data.duplicates_removed}</strong></div>
    <div class="eda-stat"><span>Date Coverage</span><strong>${data.date_min} to ${data.date_max}</strong></div>
    <div class="eda-stat"><span>Intersections</span><strong>${data.intersections_count} across ${data.areas.length} areas</strong></div>
  `;
}

async function refreshActiveSection() {
  updateReportLinks();
  if (activeSection === "overview") await loadOverview();
  else if (activeSection === "locations") await loadLocations();
  else if (activeSection === "peaks") await loadPeaks();
  else if (activeSection === "trends") await loadTrends();
  else if (activeSection === "congestion") await loadCongestion();
  else if (activeSection === "transportation") await loadTransportation();
  else if (activeSection === "map-view") await loadMap();
  else if (activeSection === "street-view") {
    if (!mapMarkersData.length) {
      const m = await fetchJson("/api/map");
      mapMarkersData = m.markers || [];
      populateStreetLocationSelect(mapMarkersData);
    }
  } else if (activeSection === "reports") await loadReportsSummary();
}

function switchSection(sectionId) {
  activeSection = sectionId;
  document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.section === sectionId));
  document.querySelectorAll(".view-section").forEach((s) => s.classList.toggle("active", s.id === `section-${sectionId}`));
  const [title, sub] = SECTION_META[sectionId] || ["Dashboard", ""];
  document.getElementById("pageTitle").textContent = title;
  document.getElementById("pageSubtitle").textContent = sub;
  document.getElementById("sidebar").classList.remove("open");
  refreshActiveSection();
}

document.addEventListener("DOMContentLoaded", async () => {
  await initFilters();
  await loadOverview();
  updateReportLinks();

  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchSection(btn.dataset.section));
  });

  document.getElementById("mobileMenuBtn").addEventListener("click", () => {
    document.getElementById("sidebar").classList.toggle("open");
  });

  document.getElementById("applyFiltersBtn").addEventListener("click", refreshActiveSection);
  document.getElementById("resetFiltersBtn").addEventListener("click", async () => {
    await initFilters();
    refreshActiveSection();
  });

  document.querySelectorAll("#trendGranularity .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#trendGranularity .seg-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      trendGranularity = btn.dataset.granularity;
      renderTrendsChart();
    });
  });

  document.getElementById("toggleHeatmap").addEventListener("change", () => {
    if (activeSection === "map-view") loadMap();
  });

  document.getElementById("loadStreetImageryBtn").addEventListener("click", () => {
    const val = document.getElementById("streetLocationSelect").value;
    if (!val) return;
    const [lat, lng] = val.split(",");
    const label = document.getElementById("streetLocationSelect").selectedOptions[0].textContent;
    fetchStreetImagery(lat, lng, label);
  });
});
