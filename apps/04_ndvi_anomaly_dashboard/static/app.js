const CHART_OPTS = {
  responsive: true,
  plugins: { legend: { display: false } },
  scales: {
    x: { ticks: { color: "#8b949e", maxTicksLimit: 6 }, grid: { color: "#30363d" } },
    y: { ticks: { color: "#8b949e" }, grid: { color: "#30363d" } },
  },
};

async function loadDashboard() {
  const [stateRes, tsRes] = await Promise.all([
    fetch("/api/state"),
    fetch("/api/timeseries"),
  ]);
  const state = await stateRes.json();
  const ts = await tsRes.json();

  // Hero card
  const z = state.z_score;
  document.getElementById("z-score").textContent = z != null ? z.toFixed(2) : "N/A";
  document.getElementById("z-score").style.color = state.status_color || "#22c55e";
  const badge = document.getElementById("status-badge");
  badge.textContent = state.status || "Unknown";
  badge.style.background = state.status_color || "#22c55e";
  badge.style.color = "#000";
  document.getElementById("current-ndvi").textContent =
    state.latest_ndvi != null ? state.latest_ndvi.toFixed(3) : "N/A";
  document.getElementById("latest-date").textContent = state.latest_date || "N/A";
  document.getElementById("updated-at").textContent =
    state.updated_at ? state.updated_at.slice(0, 16).replace("T", " ") + " UTC" : "N/A";

  // NDVI chart
  const ndviDates = ts.ndvi.map(d => d.date);
  const ndviVals = ts.ndvi.map(d => d.ndvi);
  const baseVals = ts.ndvi.map(d => d.baseline);

  new Chart(document.getElementById("ndvi-chart"), {
    type: "line",
    data: {
      labels: ndviDates,
      datasets: [
        {
          label: "NDVI",
          data: ndviVals,
          borderColor: "#22c55e",
          backgroundColor: "rgba(34,197,94,0.1)",
          tension: 0.3,
          pointRadius: 3,
          fill: true,
        },
        {
          label: "Baseline",
          data: baseVals,
          borderColor: "#8b949e",
          borderDash: [4, 4],
          tension: 0.3,
          pointRadius: 0,
        },
      ],
    },
    options: CHART_OPTS,
  });

  // Temperature chart
  const era5Dates = ts.era5.map(d => d.date);
  const tempVals = ts.era5.map(d => d.t2m);

  new Chart(document.getElementById("temp-chart"), {
    type: "line",
    data: {
      labels: era5Dates,
      datasets: [{
        data: tempVals,
        borderColor: "#f59e0b",
        backgroundColor: "rgba(245,158,11,0.1)",
        tension: 0.3,
        pointRadius: 0,
        fill: true,
      }],
    },
    options: CHART_OPTS,
  });

  // Precipitation chart
  const precipVals = ts.era5.map(d => d.tp != null ? d.tp * 1000 : null);  // m → mm
  new Chart(document.getElementById("precip-chart"), {
    type: "bar",
    data: {
      labels: era5Dates,
      datasets: [{
        data: precipVals,
        backgroundColor: "rgba(88,166,255,0.6)",
        borderColor: "#58a6ff",
        borderWidth: 1,
      }],
    },
    options: CHART_OPTS,
  });
}

loadDashboard().catch(console.error);
