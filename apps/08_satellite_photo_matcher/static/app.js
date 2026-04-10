const zone = document.getElementById("upload-zone");
const fileInput = document.getElementById("file-input");
const preview = document.getElementById("preview-img");
const loading = document.getElementById("loading");
const errorMsg = document.getElementById("error-msg");
const result = document.getElementById("result");

zone.addEventListener("click", () => fileInput.click());
zone.addEventListener("dragover", e => { e.preventDefault(); zone.classList.add("drag-over"); });
zone.addEventListener("dragleave", () => zone.classList.remove("drag-over"));
zone.addEventListener("drop", e => {
  e.preventDefault();
  zone.classList.remove("drag-over");
  if (e.dataTransfer.files[0]) processFile(e.dataTransfer.files[0]);
});
fileInput.addEventListener("change", () => {
  if (fileInput.files[0]) processFile(fileInput.files[0]);
});

async function processFile(file) {
  errorMsg.style.display = "none";
  result.style.display = "none";

  // Show preview
  const reader = new FileReader();
  reader.onload = e => {
    preview.src = e.target.result;
    preview.style.display = "block";
    document.getElementById("upload-prompt").style.display = "none";
  };
  reader.readAsDataURL(file);

  loading.style.display = "block";

  const formData = new FormData();
  formData.append("file", file);

  try {
    const resp = await fetch("/match", { method: "POST", body: formData });
    const data = await resp.json();
    loading.style.display = "none";

    if (data.error) {
      errorMsg.textContent = "⚠️ " + data.error;
      errorMsg.style.display = "block";
      return;
    }

    // Fill in results
    document.getElementById("coords").textContent =
      `${data.lat.toFixed(5)}°, ${data.lon.toFixed(5)}°`;
    document.getElementById("photo-date").textContent = data.photo_date || "Unknown";
    document.getElementById("sat-date").textContent = data.satellite_date || "Unknown";
    document.getElementById("ndvi-val").textContent =
      data.ndvi != null ? data.ndvi.toFixed(3) : "N/A";

    // Weather
    const weatherRow = document.getElementById("weather-row");
    weatherRow.innerHTML = "";
    const w = data.weather || {};
    if (w.t2m != null) weatherRow.innerHTML += `<span class="weather-tag">🌡 ${w.t2m.toFixed(1)}°C</span>`;
    if (w.tp != null) weatherRow.innerHTML += `<span class="weather-tag">🌧 ${w.tp.toFixed(1)} mm</span>`;
    if (w.wind_speed != null) weatherRow.innerHTML += `<span class="weather-tag">💨 ${w.wind_speed.toFixed(1)} m/s</span>`;

    // Photo thumb
    document.getElementById("photo-thumb").src = preview.src;

    // Satellite chips
    const base = `/result/${data.job_id}/`;
    if (data.chips.true_color) {
      document.getElementById("tc-chip").src = base + "true_color_chip.png";
    }
    if (data.chips.ndvi) {
      document.getElementById("ndvi-chip").src = base + "ndvi_chip.png";
    }

    result.style.display = "block";
  } catch (err) {
    loading.style.display = "none";
    errorMsg.textContent = "Request failed: " + err.message;
    errorMsg.style.display = "block";
  }
}
