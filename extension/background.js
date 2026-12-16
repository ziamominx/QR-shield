/* QRShield extension service worker.
   - Adds a right-click "Scan link with QRShield" item.
   - Optionally checks top-level page navigations and shows a warning page for high-risk results.
   Link warnings are off by default and need the broad host permission, which the user grants
   in the popup. The extension never reads page content and never blocks safe pages. */
const DEFAULTS = { apiBase: "http://127.0.0.1:8000", protect: false, lang: "en" };
const CACHE_TTL_MS = 5 * 60 * 1000;
const cache = new Map();

chrome.runtime.onInstalled.addListener(function () {
  chrome.contextMenus.removeAll(function () {
    chrome.contextMenus.create({
      id: "qrshield-scan-link",
      title: "Scan link with QRShield",
      contexts: ["link"]
    });
  });
});

function getSettings() {
  return new Promise(function (resolve) {
    chrome.storage.local.get(["qrs_settings"], function (res) {
      resolve(Object.assign({}, DEFAULTS, (res && res.qrs_settings) || {}));
    });
  });
}

chrome.contextMenus.onClicked.addListener(function (info) {
  if (info.menuItemId !== "qrshield-scan-link" || !info.linkUrl) return;
  chrome.windows.create({
    url: chrome.runtime.getURL("popup.html?url=" + encodeURIComponent(info.linkUrl)),
    type: "popup", width: 400, height: 640
  });
});

async function analyse(url, settings) {
  const base = settings.apiBase.replace(/\/+$/, "");
  const hit = cache.get(url);
  if (hit && Date.now() - hit.at < CACHE_TTL_MS) return hit.data;
  const res = await fetch(base + "/api/v1/scan/url?lang=" + encodeURIComponent(settings.lang || "en"), {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url: url, check_redirects: false, save_history: false })
  });
  if (!res.ok) throw new Error("scan failed");
  const data = await res.json();
  cache.set(url, { at: Date.now(), data: data });
  if (cache.size > 200) { const first = cache.keys().next().value; cache.delete(first); }
  return data;
}

chrome.webNavigation.onBeforeNavigate.addListener(async function (details) {
  if (details.frameId !== 0) return;
  if (details.url.indexOf("http://") !== 0 && details.url.indexOf("https://") !== 0) return;
  const settings = await getSettings();
  if (!settings.protect) return;
  const base = settings.apiBase.replace(/\/+$/, "");
  if (details.url.indexOf(base) === 0) return;
  if (details.url.indexOf(chrome.runtime.getURL("")) === 0) return;
  let data;
  try { data = await analyse(details.url, settings); } catch (e) { return; }
  if (data.category !== "red") return;
  // Ignore if the tab already moved somewhere else while we were checking.
  try {
    const tab = await chrome.tabs.get(details.tabId);
    if (!tab || tab.url !== details.url) return;
  } catch (e) { return; }
  await chrome.storage.session.set({
    qrs_warning: {
      url: details.url,
      label: data.label,
      message: data.buddy ? data.buddy.message : data.message,
      flags: (data.flags || []).filter(function (f) { return f.severity !== "low"; }).slice(0, 5).map(function (f) { return { title: f.title, detail: f.detail, severity: f.severity }; }),
      score: data.score
    }
  });
  chrome.tabs.update(details.tabId, { url: chrome.runtime.getURL("warning.html?tabId=" + details.tabId) });
});
