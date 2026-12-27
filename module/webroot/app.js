const MODDIR = "/data/adb/modules/oneui9_dark_icons";
const APPS = [
  { id: "phone", label: "Phone" },
  { id: "messages", label: "Messages" },
  { id: "contacts", label: "Contacts" },
  { id: "camera", label: "Camera" },
  { id: "gallery", label: "Gallery" },
  { id: "settings", label: "Settings" },
  { id: "clock", label: "Clock" },
  { id: "calendar", label: "Calendar" },
  { id: "calculator", label: "Calculator" },
  { id: "myfiles", label: "My Files" },
  { id: "internet", label: "Internet" },
  { id: "notes", label: "Notes" },
  { id: "weather", label: "Weather" },
  { id: "store", label: "Galaxy Store" },
  { id: "music", label: "Music" },
  { id: "health", label: "Health" },
];

let previewStyle = "oneui_dark";
let activeStyle = "oneui_dark";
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

function renderIconGrid(style) {
  const grid = document.getElementById("iconGrid");
  grid.innerHTML = APPS.map(
    (app) => `
      <div class="app-tile">
        <img src="previews/${style}/${app.id}.svg" alt="${app.label}" loading="lazy" />
        <span>${app.label}</span>
      </div>
    `
  ).join("");
}

function setActiveStyleUI(style) {
  activeStyle = style;
  const labels = {
    oneui_dark: "One UI 9 Dark",
    ios27_dark: "iOS 27 Dark",
    stock: "Stock (Off)",
  };
  document.getElementById("activeStyleLabel").textContent = labels[style] || style;
  document.querySelectorAll(".style-card").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.style === style);
  });
  if (style === "oneui_dark" || style === "ios27_dark") {
    previewStyle = style;
    document.querySelectorAll(".tab").forEach((t) => {
      t.classList.toggle("active", t.dataset.preview === previewStyle);
    });
    renderIconGrid(previewStyle);
  }
}

function renderDiagnostics(status) {
  const list = document.getElementById("diagList");
  const diagCount = document.getElementById("diagCount");
  const overlayBadge = document.getElementById("overlayBadge");
  const deviceBadge = document.getElementById("deviceBadge");

  if (!status) {
    deviceBadge.textContent = "Browser Preview Mode";
    overlayBadge.textContent = "16 Apps · 2 Styles";
    diagCount.textContent = "Demo";
    list.innerHTML = `<p class="muted">Open this WebUI inside KernelSU Manager on your Samsung One UI 9 device to toggle live RRO overlays.</p>`;
    return;
  }

  const oneuiStr = status.oneui ? `One UI ${Math.floor(Number(status.oneui) / 10000)}.${Math.floor((Number(status.oneui) % 10000) / 100)}` : "One UI";
  deviceBadge.textContent = `${status.model} · Android ${status.androidRelease} (API ${status.api}) · ${oneuiStr}`;
  overlayBadge.textContent = `${status.activeCount} Active / ${status.registeredCount} Registered`;
  diagCount.textContent = `${status.apkCount} APKs installed`;

  if (!status.overlays || status.overlays.length === 0) {
    list.innerHTML = `<p class="muted">No RRO overlays registered yet. Ensure compiled APKs exist in /system/product/overlay, reboot once, and disable "Umount modules by default" in KernelSU Manager.</p>`;
    return;
  }

  list.innerHTML = status.overlays
    .map(
      (item) => `
        <div class="diag-item">
          <span class="diag-pkg">${item.pkg.replace("io.ksu.oneui9.darkicons.", "")}</span>
          <span class="diag-state ${item.state}">${item.state}</span>
        </div>
      `
    )
    .join("");
}

async function refreshStatus() {
  if (!hasKsuBridge()) {
    setActiveStyleUI(activeStyle);
    renderDiagnostics(null);
    return;
  }
  const res = await ksuExec(`sh "${MODDIR}/scripts/status.sh"`);
  if (res.errno === 0 && res.stdout.trim().startsWith("{")) {
    try {
      const data = JSON.parse(res.stdout.trim());
      setActiveStyleUI(data.style || "oneui_dark");
      document.getElementById("autoRefreshToggle").checked = Boolean(data.autoRefresh);
      renderDiagnostics(data);
      return;
    } catch (_) {}
  }
  showToast("Could not read overlay status");
}

async function applyStyle(style) {
  setActiveStyleUI(style);
  if (!hasKsuBridge()) {
    showToast(`Preview switched to ${style}`);
    return;
  }
  const autoRefresh = document.getElementById("autoRefreshToggle").checked;
  const flag = autoRefresh ? "--refresh-launcher" : "--no-refresh";
  showToast("Applying overlays...");
  const res = await ksuExec(`sh "${MODDIR}/scripts/apply_style.sh" "${style}" "${flag}"`);
  if (res.errno === 0) {
    showToast(`Applied ${style} (${res.stdout.trim()})`);
    await refreshStatus();
  } else {
    showToast(`Failed: ${res.stderr || res.errno}`);
  }
}

document.querySelectorAll(".style-card").forEach((btn) => {
  btn.addEventListener("click", () => applyStyle(btn.dataset.style));
});

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    previewStyle = tab.dataset.preview;
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t === tab));
    renderIconGrid(previewStyle);
  });
});

document.getElementById("refreshBtn").addEventListener("click", refreshStatus);

renderIconGrid(previewStyle);
refreshStatus();
