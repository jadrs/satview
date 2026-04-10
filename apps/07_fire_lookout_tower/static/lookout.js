// Paravachasca AOI bounding box
const AOI_BBOX = [[-31.895, -64.633], [-31.505, -64.197]];
const AOI_CENTER = [-31.7, -64.4];

// --- Map setup ---
const map = L.map("map").setView(AOI_CENTER, 11);

L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: "© OpenStreetMap contributors",
  maxZoom: 18,
}).addTo(map);

// AOI rectangle
L.rectangle(AOI_BBOX, {
  color: "#58a6ff",
  weight: 2,
  fillOpacity: 0.05,
}).addTo(map);

// Fire layer group
const fireLayer = L.layerGroup().addTo(map);

// --- Dashboard data ---
async function refreshDashboard() {
  const [stateRes, firesRes] = await Promise.all([
    fetch("/api/state"),
    fetch("/api/fires.geojson"),
  ]);
  const state = await stateRes.json();
  const fires = await firesRes.json();

  // FWI panel
  const fwi = state.fwi || {};
  document.getElementById("fwi-value").textContent =
    fwi.fwi != null ? fwi.fwi.toFixed(1) : "N/A";
  document.getElementById("fwi-value").style.color = state.danger_color || "#22c55e";

  const badge = document.getElementById("danger-badge");
  badge.textContent = fwi.danger_label || "Unknown";
  badge.style.background = state.danger_color || "#22c55e";

  ["ffmc", "dmc", "dc", "isi", "bui"].forEach(k => {
    const el = document.getElementById(k);
    if (el) el.textContent = fwi[k] != null ? fwi[k].toFixed(1) : "N/A";
  });

  // Weather
  const w = state.weather || {};
  const weatherGrid = document.getElementById("weather-grid");
  weatherGrid.innerHTML = "";
  const weatherItems = [
    { label: "Temp", val: w.t2m != null ? `${w.t2m.toFixed(1)}°C` : "N/A" },
    { label: "Humidity", val: w.relative_humidity != null ? `${w.relative_humidity.toFixed(0)}%` : "N/A" },
    { label: "Wind", val: w.wind_speed != null ? `${w.wind_speed.toFixed(1)} km/h` : "N/A" },
    { label: "Rain", val: w.tp != null ? `${w.tp.toFixed(1)} mm` : "N/A" },
  ];
  weatherItems.forEach(item => {
    weatherGrid.innerHTML += `<div class="w-item"><div class="muted">${item.label}</div><div class="val">${item.val}</div></div>`;
  });

  // Fire count
  const fc = fires.features ? fires.features.length : 0;
  document.getElementById("fire-count").textContent = fc > 0 ? `🔥 ${fc} detected` : "✅ None";
  document.getElementById("fire-count").style.color = fc > 0 ? "#ef4444" : "#22c55e";

  const alertBar = document.getElementById("alert-bar");
  if (fc > 0) {
    alertBar.textContent = `⚠️ ${fc} ACTIVE FIRE DETECTION(S) IN AOI`;
    alertBar.className = "fire-alert";
  } else {
    alertBar.textContent = "";
  }

  const ua = state.updated_at ? state.updated_at.slice(0, 16).replace("T", " ") + " UTC" : "–";
  document.getElementById("updated-at").textContent = `Updated: ${ua}`;

  // Fires on map
  fireLayer.clearLayers();
  (fires.features || []).forEach(f => {
    const [lng, lat] = f.geometry.coordinates;
    const frp = f.properties.frp || 0;
    const radius = Math.max(8, Math.min(40, frp / 2));
    L.circleMarker([lat, lng], {
      radius,
      color: "#ef4444",
      fillColor: "#fca5a5",
      fillOpacity: 0.7,
      weight: 1,
    })
      .bindPopup(`<b>Active Fire</b><br>FRP: ${frp.toFixed(1)} MW<br>Date: ${f.properties.acq_date} ${f.properties.acq_time}`)
      .addTo(fireLayer);
  });
}

refreshDashboard();
setInterval(refreshDashboard, 5 * 60 * 1000);  // refresh every 5 min
