const MODDIR = "/data/adb/modules/oneui9_dark_icons";
const APPS = [
  { id: "phone", label: "Phone", cat: "samsung" },
  { id: "messages", label: "Messages", cat: "samsung" },
  { id: "contacts", label: "Contacts", cat: "samsung" },
  { id: "camera", label: "Camera", cat: "samsung" },
  { id: "gallery", label: "Gallery", cat: "samsung" },
  { id: "settings", label: "Settings", cat: "samsung" },
  { id: "clock", label: "Clock", cat: "samsung" },
  { id: "calendar", label: "Calendar", cat: "samsung" },
  { id: "calculator", label: "Calculator", cat: "samsung" },
  { id: "myfiles", label: "My Files", cat: "samsung" },
  { id: "internet", label: "Internet", cat: "samsung" },
  { id: "notes", label: "Notes", cat: "samsung" },
  { id: "weather", label: "Weather", cat: "samsung" },
  { id: "store", label: "Galaxy Store", cat: "samsung" },
  { id: "music", label: "Music", cat: "samsung" },
  { id: "health", label: "Health", cat: "samsung" },
  { id: "whatsapp", label: "WhatsApp", cat: "third_party" },
  { id: "instagram", label: "Instagram", cat: "third_party" },
  { id: "youtube", label: "YouTube", cat: "third_party" },
  { id: "tiktok", label: "TikTok", cat: "third_party" },
  { id: "x", label: "X", cat: "third_party" },
  { id: "telegram", label: "Telegram", cat: "third_party" },
  { id: "discord", label: "Discord", cat: "third_party" },
  { id: "spotify", label: "Spotify", cat: "third_party" },
  { id: "chrome", label: "Chrome", cat: "third_party" },
  { id: "gmail", label: "Gmail", cat: "third_party" },
  { id: "maps", label: "Maps", cat: "third_party" },
  { id: "photos", label: "Photos", cat: "third_party" },
  { id: "playstore", label: "Play Store", cat: "third_party" },
  { id: "reddit", label: "Reddit", cat: "third_party" },
  { id: "snapchat", label: "Snapchat", cat: "third_party" },
  { id: "facebook", label: "Facebook", cat: "third_party" },
  { id: "messenger", label: "Messenger", cat: "third_party" },
  { id: "netflix", label: "Netflix", cat: "third_party" },
  { id: "chatgpt", label: "ChatGPT", cat: "third_party" },
  { id: "github", label: "GitHub", cat: "third_party" },
  { id: "brave", label: "Brave", cat: "third_party" },
  { id: "drive", label: "Drive", cat: "third_party" },
  { id: "amazon", label: "Amazon", cat: "third_party" },
  { id: "uber", label: "Uber", cat: "third_party" },
];

let previewStyle = "oneui_dark";
let activeStyle = "oneui_dark";
let activeCategory = "all";
let cbCounter = 0;

function hasKsuBridge() {
  return typeof window.ksu !== "undefined" && typeof window.ksu.exec === "function";
}

function ksuExec(cmd) {
  return new Promise((resolve, reject) => {
    if (!hasKsuBridge()) {
      resolve({ errno: -1, stdout: "", stderr: "Preview mode (outside KernelSU)" });
      return;
    }
    const cbName = `__ksu_cb_${Date.now()}_${++cbCounter}`;
    window[cbName] = (errno, stdout, stderr) => {
      delete window[cbName];
      resolve({ errno: Number(errno), stdout: String(stdout || ""), stderr: String(stderr || "") });
    };
    try {
      window.ksu.exec(cmd, "{}", cbName);
    } catch (err) {
      delete window[cbName];
      reject(err);
    }
  });
}

function showToast(msg) {
  if (hasKsuBridge() && typeof window.ksu.toast === "function") {
    try { window.ksu.toast(msg); } catch (_) {}
  }
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => el.classList.remove("show"), 2600);
}

function renderIconGrid() {
  const grid = document.getElementById("iconGrid");
  const filtered = activeCategory === "all" ? APPS : APPS.filter((a) => a.cat === activeCategory);
  grid.innerHTML = filtered
    .map(
      (app) => `
      <div class="app-tile">
        <img src="previews/${previewStyle}/${app.id}.svg" alt="${app.label}" loading="lazy" />
        <span>${app.label}</span>
      </div>
    `
    )
    .join("");
}

function setActiveStyleUI(style) {
  activeStyle = style;
  const labels = {
    ios27_auto: "iOS 27 Auto (Light ↔ Dark)",
    ios27_dark: "iOS 27 Dark",
    ios27_light: "iOS 27 Light",
    oneui_dark: "One UI 9 Dark",
    stock: "Stock (Off)",
  };
  document.getElementById("activeStyleLabel").textContent = labels[style] || style;
  document.querySelectorAll(".style-card").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.style === style);
  });
  if (style === "oneui_dark" || style === "ios27_dark" || style === "ios27_auto") {
    previewStyle = style === "oneui_dark" ? "oneui_dark" : "ios27_dark";
    document.querySelectorAll(".tab").forEach((t) => {
      t.classList.toggle("active", t.dataset.preview === previewStyle);
    });
    renderIconGrid();
  }
}

function renderDiagnostics(status, errDetail) {
  const list = document.getElementById("diagList");
  const diagCount = document.getElementById("diagCount");
  const overlayBadge = document.getElementById("overlayBadge");
  const deviceBadge = document.getElementById("deviceBadge");

  if (errDetail) {
    overlayBadge.textContent = "Status Error";
    list.innerHTML = `<p class="muted">${errDetail}</p>`;
    return;
  }

  if (!status) {
    deviceBadge.textContent = "Browser Preview Mode";
    overlayBadge.textContent = "40 Apps · 2 Styles";
    diagCount.textContent = "Demo";
    list.innerHTML = `<p class="muted">Open this WebUI inside KernelSU Manager on your Samsung One UI 9 device to toggle live RRO overlays.</p>`;
    return;
  }

  const oneuiStr = status.oneui
    ? `One UI ${Math.floor(Number(status.oneui) / 10000)}.${Math.floor((Number(status.oneui) % 10000) / 100)}`
    : "One UI";
  deviceBadge.textContent = `${status.model} · Android ${status.androidRelease} (API ${status.api}) · ${oneuiStr}`;

  const totalHits = (Number(status.customHits) || 0) + (Number(status.autoHits) || 0);
  if (status.hookActive) {
    overlayBadge.textContent = `Hook Active · ${totalHits} Icons Darkened`;
    diagCount.textContent = `${status.iconCount} Custom PNGs`;
  } else if (status.engineInstalled) {
    overlayBadge.textContent = "Enable in Vector Manager";
    diagCount.textContent = "Engine Installed";
  } else {
    overlayBadge.textContent = "Engine Not Installed";
    diagCount.textContent = "Reboot Needed";
  }

  const rows = [
    { label: "Engine APK (io.rayxvyy.oneui9dark)", val: status.engineInstalled ? "installed" : "missing", cls: status.engineInstalled ? "enabled" : "unavailable" },
    { label: "Vector Runtime Hook", val: status.hookActive ? `active (${status.hookHost || "launcher"})` : "waiting", cls: status.hookActive ? "enabled" : "unavailable" },
    { label: "Custom Dark Icons Applied", val: `${status.customHits || 0}`, cls: "enabled" },
    { label: "3rd-Party Apps Auto-Darkened", val: `${status.autoHits || 0}`, cls: "enabled" },
    { label: "Bundled High-Res PNGs", val: `${status.iconCount || 0} / style`, cls: "disabled" },
  ];

  let html = rows
    .map(
      (r) => `
        <div class="diag-item">
          <span class="diag-pkg">${r.label}</span>
          <span class="diag-state ${r.cls}">${r.val}</span>
        </div>
      `
    )
    .join("");

  if (!status.hookActive) {
    html += `<p class="muted" style="margin-top:8px;">Open <strong>Vector Manager → Modules</strong>, enable <strong>One UI 9 &amp; iOS 27 Dark Icons Engine</strong> (One UI Home, SystemUI &amp; Settings are pre-selected), then tap a style above to restart One UI Home.</p>`;
  }
  list.innerHTML = html;
}

async function refreshStatus() {
  if (!hasKsuBridge()) {
    setActiveStyleUI(activeStyle);
    renderDiagnostics(null);
    return;
  }
  try {
    const res = await ksuExec(`sh "${MODDIR}/scripts/status.sh"`);
    const out = (res.stdout || "").trim();
    if (res.errno === 0 && out.startsWith("{")) {
      const data = JSON.parse(out);
      setActiveStyleUI(data.style || "oneui_dark");
      document.getElementById("autoRefreshToggle").checked = Boolean(data.autoRefresh);
      document.getElementById("universalDarkToggle").checked = Boolean(data.universalDark);
      document.getElementById("autoSyncNightToggle").checked = Boolean(data.autoSyncNight);
      renderDiagnostics(data);
      return;
    }
    const detail = `errno=${res.errno} | stdout=${out.slice(0, 180)} | stderr=${(res.stderr || "").slice(0, 180)}`;
    renderDiagnostics(null, detail);
    showToast("Status check returned an error — see Diagnostics");
  } catch (err) {
    renderDiagnostics(null, `JS error: ${err.message || err}`);
    showToast("Status parse error — see Diagnostics");
  }
}

async function applyStyle(style) {
  setActiveStyleUI(style);
  if (!hasKsuBridge()) {
    showToast(`Preview switched to ${style}`);
    return;
  }
  const autoRefresh = document.getElementById("autoRefreshToggle").checked;
  const flag = autoRefresh ? "--refresh-launcher" : "--no-refresh";
  showToast("Applying dark icons...");
  const res = await ksuExec(`sh "${MODDIR}/scripts/apply_style.sh" "${style}" "${flag}"`);
  if (res.errno === 0) {
    showToast(`Applied ${style} (${res.stdout.trim()})`);
    await refreshStatus();
  } else {
    showToast(`Failed: ${res.stderr || res.errno}`);
  }
}

async function saveToggle(key, checked) {
  const val = checked ? "1" : "0";
  if (!hasKsuBridge()) {
    showToast(`${key}=${val} (preview)`);
    return;
  }
  const res = await ksuExec(`sh "${MODDIR}/scripts/apply_style.sh" --config "${key}" "${val}"`);
  if (res.errno === 0) {
    showToast(`Saved ${key === "UNIVERSAL_DARK_ALL" ? "All-Apps Auto-Dark" : key === "AUTO_SYNC_NIGHT" ? "Dark Mode Auto-Sync" : "Auto-Refresh"}: ${checked ? "ON" : "OFF"}`);
  } else {
    showToast(`Config error: ${res.stderr || res.errno}`);
  }
}

document.querySelectorAll(".style-card").forEach((btn) => {
  btn.addEventListener("click", () => applyStyle(btn.dataset.style));
});

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    previewStyle = tab.dataset.preview;
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t === tab));
    renderIconGrid();
  });
});

document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    activeCategory = chip.dataset.cat;
    document.querySelectorAll(".chip").forEach((c) => c.classList.toggle("active", c === chip));
    renderIconGrid();
  });
});

document.getElementById("universalDarkToggle").addEventListener("change", (e) => {
  saveToggle("UNIVERSAL_DARK_ALL", e.target.checked);
});
document.getElementById("autoSyncNightToggle").addEventListener("change", (e) => {
  saveToggle("AUTO_SYNC_NIGHT", e.target.checked);
});
document.getElementById("autoRefreshToggle").addEventListener("change", (e) => {
  saveToggle("AUTO_REFRESH_LAUNCHER", e.target.checked);
});
document.getElementById("refreshBtn").addEventListener("click", refreshStatus);

renderIconGrid();
refreshStatus();
