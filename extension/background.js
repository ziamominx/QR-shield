/* QRShield extension service worker.
   - Adds a right-click "Scan link with QRShield" item.
   - Optionally checks top-level page navigations and shows a warning page for high-risk results.
   - Optionally injects content.js to check links, visible URLs and QR images on pages.
   Link warnings and page scanning are off by default and need the broad host permission,
   which the user grants in the popup. The extension never opens scanned links. */
const DEFAULTS = { apiBase: "http://127.0.0.1:8000", protect: false, autoScan: false, lang: "en" };
const CACHE_TTL_MS = 5 * 60 * 1000;
const BROAD_ORIGINS = ["http://*/*", "https://*/*"];
const CONTENT_ID = "qrshield-page-scan";
const BATCH_SIZE = 40;
const MAX_QR_BYTES = 5 * 1024 * 1024;
const cache = new Map();
const qrCache = new Map();
const pending = new Map();
const lastPage = new Map();
let syncQueue = Promise.resolve();

chrome.runtime.onInstalled.addListener(function () {
  chrome.contextMenus.removeAll(function () {
    chrome.contextMenus.create({
      id: "qrshield-scan-link",
      title: "Scan link with QRShield",
      contexts: ["link"]
    });
  });
  requestSync(false);
});

chrome.runtime.onStartup.addListener(function () { requestSync(false); });
chrome.permissions.onAdded.addListener(function () { requestSync(true); });
chrome.permissions.onRemoved.addListener(function () { requestSync(true); });
chrome.storage.onChanged.addListener(function (changes, area) {
  if (area === "local" && changes.qrs_settings) requestSync(true);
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
  if (cache.size > 400) { const first = cache.keys().next().value; cache.delete(first); }
  return data;
}

// ---------------------------------------------------------------- page scanning

function requestSync(injectOpenTabs) {
  syncQueue = syncQueue.then(function () { return syncPageScan(injectOpenTabs); }).catch(function () {});
  return syncQueue;
}

async function syncPageScan(injectOpenTabs) {
  const settings = await getSettings();
  let hasPerm = false;
  try { hasPerm = await chrome.permissions.contains({ origins: BROAD_ORIGINS }); } catch (e) { /* ignore */ }
  const want = !!(settings.autoScan && hasPerm);
  let registered = [];
  try { registered = await chrome.scripting.getRegisteredContentScripts({ ids: [CONTENT_ID] }); } catch (e) { registered = []; }
  if (want && !registered.length) {
    await chrome.scripting.registerContentScripts([{
      id: CONTENT_ID, matches: BROAD_ORIGINS, js: ["content.js"], runAt: "document_idle", persistAcrossSessions: true
    }]);
  } else if (!want && registered.length) {
    await chrome.scripting.unregisterContentScripts({ ids: [CONTENT_ID] });
  }
  if (want && injectOpenTabs) {
    let tabs = [];
    try { tabs = await chrome.tabs.query({ url: BROAD_ORIGINS }); } catch (e) { tabs = []; }
    for (const tab of tabs) {
      if (!tab.id || !tab.url || !/^https?:\/\//i.test(tab.url)) continue;
      try { await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ["content.js"] }); } catch (e) { /* skip restricted tabs */ }
    }
  }
}

async function scanUrls(urls) {
  const settings = await getSettings();
  const base = settings.apiBase.replace(/\/+$/, "");
  const out = new Array(urls.length);
  const missing = [];
  const positions = new Map();
  urls.forEach(function (u, i) {
    if (typeof u !== "string" || !u) return;
    const hit = cache.get(u);
    if (hit && Date.now() - hit.at < CACHE_TTL_MS) { out[i] = hit.data; return; }
    if (!positions.has(u)) { positions.set(u, [i]); missing.push(u); }
    else positions.get(u).push(i);
  });
  for (let start = 0; start < missing.length; start += BATCH_SIZE) {
    const chunk = missing.slice(start, start + BATCH_SIZE);
    const res = await fetch(base + "/api/v1/scan/urls?lang=" + encodeURIComponent(settings.lang || "en"), {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ urls: chunk })
    });
    if (!res.ok) throw new Error("scan failed");
    const data = await res.json();
    (data.results || []).forEach(function (item, j) {
      const u = chunk[j];
      if (!u || !item) return;
      cache.set(u, { at: Date.now(), data: item });
      if (cache.size > 400) { const first = cache.keys().next().value; cache.delete(first); }
      (positions.get(u) || []).forEach(function (i) { out[i] = item; });
    });
  }
  return out;
}

async function scanQrImage(rawUrl) {
  if (typeof rawUrl !== "string" || !/^(https?:\/\/|data:image\/)/i.test(rawUrl)) return { qr: false };
  const settings = await getSettings();
  const base = settings.apiBase.replace(/\/+$/, "");
  const hit = qrCache.get(rawUrl);
  if (hit && Date.now() - hit.at < CACHE_TTL_MS) return hit.data;
  let res;
  try { res = await fetch(rawUrl, { credentials: "omit" }); } catch (e) { return { qr: false, error: "fetch_failed" }; }
  if (!res.ok) return { qr: false, error: "fetch_failed" };
  const ct = (res.headers.get("content-type") || "").toLowerCase();
  if (ct && !ct.startsWith("image/") && !ct.startsWith("application/octet-stream")) return { qr: false };
  let buf;
  try { buf = await res.arrayBuffer(); } catch (e) { return { qr: false, error: "fetch_failed" }; }
  if (!buf.byteLength) return { qr: false };
  if (buf.byteLength > MAX_QR_BYTES) return { qr: false, error: "too_large" };
  const type = ct.startsWith("image/") ? ct.split(";")[0] : "image/png";
  const form = new FormData();
  form.append("file", new Blob([buf], { type: type }), "image");
  let api;
  try {
    api = await fetch(base + "/api/v1/scan/qr?lang=" + encodeURIComponent(settings.lang || "en") + "&save_history=false", {
      method: "POST", body: form
    });
  } catch (e) { return { qr: false, error: "scan_failed" }; }
  let data = {};
  try { data = await api.json(); } catch (e) { /* ignore */ }
  if (!api.ok) {
    const code = (data && data.error && data.error.code) || "scan_failed";
    const out = { qr: false, error: code };
    if (code === "rate_limited") out.rate_limited = true;
    if (code === "qr_not_decoded" || code === "invalid_image") {
      qrCache.set(rawUrl, { at: Date.now(), data: out });
      if (qrCache.size > 100) qrCache.delete(qrCache.keys().next().value);
    }
    return out;
  }
  const codes = (data.codes || []).map(function (c) {
    return {
      payload: c.payload, payload_type: c.payload_type, category: c.category, label: c.label, message: c.message,
      flags: (c.flags || []).filter(function (f) { return f.severity !== "low"; }).slice(0, 3).map(function (f) {
        return { title: f.title, severity: f.severity };
      })
    };
  });
  const out = { qr: true, category: data.category, label: data.label, message: data.message, codes: codes, buddy: data.buddy };
  qrCache.set(rawUrl, { at: Date.now(), data: out });
  if (qrCache.size > 100) qrCache.delete(qrCache.keys().next().value);
  return out;
}

chrome.runtime.onMessage.addListener(function (msg, sender, sendResponse) {
  if (!msg || !msg.type) return;
  if (msg.type === "qrs_scan_urls") {
    scanUrls(Array.isArray(msg.urls) ? msg.urls : []).then(
      function (results) { sendResponse(results); },
      function () { sendResponse({ error: "scan_failed" }); }
    );
    return true;
  }
  if (msg.type === "qrs_scan_qr") {
    scanQrImage(msg.url || "").then(
      function (result) { sendResponse(result); },
      function () { sendResponse({ qr: false, error: "scan_failed" }); }
    );
    return true;
  }
});

// ---------------------------------------------------------------- link warnings

// Remember the last real page in each tab so the warning page can return to it.
chrome.webNavigation.onCommitted.addListener(function (details) {
  if (details.frameId !== 0) return;
  if (details.url.indexOf("http://") !== 0 && details.url.indexOf("https://") !== 0) return;
  lastPage.set(details.tabId, details.url);
  clearBypass(details.tabId);
});

chrome.tabs.onRemoved.addListener(function (tabId) {
  lastPage.delete(tabId);
  pending.delete(tabId);
});

// A pass given by "continue anyway" stays valid until that navigation ends
// (an HTTP to HTTPS upgrade fires onBeforeNavigate a second time).
function clearBypass(tabId) {
  chrome.storage.session.get(["qrs_bypass"], function (res) {
    const b = res && res.qrs_bypass;
    if (b && b.tabId === tabId) chrome.storage.session.remove("qrs_bypass");
  });
}

function sameUrl(a, b) {
  const clean = function (u) { return String(u || "").replace(/^https?:\/\//i, "").replace(/\/+$/, ""); };
  return clean(a) === clean(b);
}

chrome.webNavigation.onBeforeNavigate.addListener(async function (details) {
  if (details.frameId !== 0) return;
  if (details.url.indexOf("http://") !== 0 && details.url.indexOf("https://") !== 0) return;
  const settings = await getSettings();
  if (!settings.protect) return;
  const base = settings.apiBase.replace(/\/+$/, "");
  if (details.url.indexOf(base) === 0) return;
  if (details.url.indexOf(chrome.runtime.getURL("")) === 0) return;
  // Pass set by "continue anyway" on the warning page for this tab and link.
  const session = await chrome.storage.session.get(["qrs_bypass"]);
  const bypass = session && session.qrs_bypass;
  if (bypass && bypass.tabId === details.tabId && sameUrl(bypass.url, details.url) && Date.now() - bypass.at < 15000) return;
  pending.set(details.tabId, details.url);
  let data;
  try {
    data = await analyse(details.url, settings);
  } catch (e) {
    if (pending.get(details.tabId) === details.url) pending.delete(details.tabId);
    return;
  }
  // Ignore if the tab started another navigation while we were checking.
  if (pending.get(details.tabId) !== details.url) return;
  pending.delete(details.tabId);
  if (data.category !== "red") return;
  const prev = lastPage.get(details.tabId) || "";
  await chrome.storage.session.set({
    qrs_warning: {
      url: details.url,
      prevUrl: sameUrl(prev, details.url) ? "" : prev,
      label: data.label,
      message: data.buddy ? data.buddy.message : data.message,
      flags: (data.flags || []).filter(function (f) { return f.severity !== "low"; }).slice(0, 5).map(function (f) { return { title: f.title, detail: f.detail, severity: f.severity }; }),
      score: data.score
    }
  });
  chrome.tabs.update(details.tabId, { url: chrome.runtime.getURL("warning.html?tabId=" + details.tabId) });
});
