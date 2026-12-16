/* QRShield page scanner (content script).
   Finds visible links, plain-text URLs and QR images on a page, checks them with the local
   QRShield API through the service worker, and marks risky items. It never opens links and
   does not read form fields. It runs only when the user turns on automatic page checks. */
(function () {
  "use strict";
  if (window.__qrshieldPageScan) return;
  window.__qrshieldPageScan = true;
  if (typeof chrome === "undefined" || !chrome.storage || !chrome.runtime) {
    window.__qrshieldPageScan = false;
    return;
  }

  const MAX_URLS = 150;
  const MAX_IMAGES = 24;
  const URL_BATCH = 30;
  const FLUSH_MS = 400;
  const COLORS = { green: "#3ce6ac", amber: "#fdb022", red: "#f04459", gray: "#8b95a5" };
  const TEXT_URL_RE = /https?:\/\/[^\s<>"'`]+/gi;

  let settings = { apiBase: "http://127.0.0.1:8000", protect: false, autoScan: false, lang: "en" };
  let started = false;
  let stopped = false;

  let panelHost = null;
  let pillEl = null;
  let pillText = null;
  let pillDot = null;
  let listEl = null;
  let itemsEl = null;

  const urlState = new Map();
  const risks = [];
  const riskKeys = new Set();
  const stats = { urls: 0, qr: 0, failed: 0, finished: 0 };
  let urlQueue = [];
  let flushTimer = null;

  const anchorsSeen = new WeakSet();
  const imgsSeen = new WeakSet();
  const markedAnchors = new WeakSet();
  const marks = [];
  const styledImgs = [];

  let urlObserver = null;
  let imgObserver = null;
  let domObserver = null;
  const pendingRoots = new Set();
  let textTimer = null;

  let qrStarted = 0;
  let qrActive = 0;
  const qrQueue = [];

  // ------------------------------------------------------------------ panel UI

  function applyCss(root, css) {
    try {
      const sheet = new CSSStyleSheet();
      sheet.replaceSync(css);
      root.adoptedStyleSheets = [sheet];
      return;
    } catch (e) { /* fall back to a style element */ }
    const st = document.createElement("style");
    st.textContent = css;
    root.appendChild(st);
  }

  function ensurePanel() {
    if (panelHost || stopped) return;
    panelHost = document.createElement("qrshield-panel");
    panelHost.setAttribute("aria-label", "QRShield page check");
    const shadow = panelHost.attachShadow({ mode: "open" });

    const css =
      ":host{position:fixed;right:16px;bottom:16px;z-index:2147483647;font:13px/1.45 'Segoe UI',system-ui,sans-serif;color:#f5f7fa}" +
      ".pill{display:inline-flex;align-items:center;gap:8px;max-width:330px;background:#0f1319;color:#f5f7fa;border:1px solid rgba(255,255,255,.14);border-radius:999px;padding:8px 14px;cursor:pointer;font:inherit;box-shadow:0 10px 28px rgba(0,0,0,.45)}" +
      ".pill:hover{border-color:rgba(0,195,255,.55)}" +
      ".pill:focus-visible{outline:2px solid #00c3ff;outline-offset:2px}" +
      ".dot{width:9px;height:9px;border-radius:50%;background:#00c3ff;flex:0 0 9px}" +
      ".pill-text{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}" +
      ".list{margin-top:8px;width:330px;max-height:280px;overflow:auto;background:#0f1319;border:1px solid rgba(255,255,255,.14);border-radius:14px;padding:10px 12px;box-shadow:0 18px 44px rgba(0,0,0,.5)}" +
      ".list[hidden]{display:none}" +
      ".head{font-weight:650;font-size:12px;color:#9aa4b2;margin-bottom:6px}" +
      ".item{border-top:1px solid rgba(255,255,255,.09);padding:7px 0}" +
      ".item:first-child{border-top:0}" +
      ".row{display:flex;align-items:center;gap:6px}" +
      ".chip{font-size:10.5px;font-weight:700;text-transform:uppercase;letter-spacing:.03em;border:1px solid currentColor;border-radius:999px;padding:1px 7px}" +
      ".kind{font-size:11px;color:#9aa4b2}" +
      ".payload{font-family:Consolas,ui-monospace,monospace;font-size:11px;color:#dbe3ee;word-break:break-all;margin-top:3px}" +
      ".msg{font-size:11.5px;color:#9aa4b2;margin-top:2px}" +
      ".foot{border-top:1px solid rgba(255,255,255,.09);margin-top:4px;padding-top:6px;font-size:10.5px;color:#9aa4b2}" +
      ".empty{font-size:12px;color:#9aa4b2}";

    const wrap = document.createElement("div");
    pillEl = document.createElement("button");
    pillEl.type = "button";
    pillEl.className = "pill";
    pillEl.setAttribute("aria-expanded", "false");
    pillDot = document.createElement("span");
    pillDot.className = "dot";
    pillText = document.createElement("span");
    pillText.className = "pill-text";
    pillText.textContent = "QRShield: checking page…";
    pillEl.appendChild(pillDot);
    pillEl.appendChild(pillText);

    listEl = document.createElement("div");
    listEl.className = "list";
    listEl.hidden = true;
    const head = document.createElement("div");
    head.className = "head";
    head.textContent = "Items with warning signs";
    itemsEl = document.createElement("div");
    const foot = document.createElement("div");
    foot.className = "foot";
    foot.textContent = "Checked with your local QRShield API. Lower risk is not a guarantee.";
    listEl.appendChild(head);
    listEl.appendChild(itemsEl);
    listEl.appendChild(foot);

    pillEl.addEventListener("click", function () {
      listEl.hidden = !listEl.hidden;
      pillEl.setAttribute("aria-expanded", listEl.hidden ? "false" : "true");
    });

    wrap.appendChild(pillEl);
    wrap.appendChild(listEl);
    applyCss(shadow, css);
    shadow.appendChild(wrap);
    (document.body || document.documentElement).appendChild(panelHost);
  }

  function updatePanel() {
    if (!panelHost) return;
    const high = risks.filter(function (r) { return r.category === "red"; }).length;
    const med = risks.filter(function (r) { return r.category === "amber"; }).length;
    const checking = urlQueue.length > 0 || qrQueue.length > 0 || qrActive > 0;
    let text;
    if (!stats.finished && checking) {
      text = "QRShield: checking page…";
    } else if (!stats.urls && !stats.qr && stats.failed && !checking) {
      text = "QRShield: could not check this page";
    } else {
      text = "QRShield: " + stats.urls + " link" + (stats.urls === 1 ? "" : "s") + " · " + stats.qr + " QR" + (stats.qr === 1 ? "" : "s") +
        (risks.length ? " · " + risks.length + " warning" + (risks.length === 1 ? "" : "s") : "");
      if (checking) text += " · checking more…";
      if (stats.failed && (stats.urls || stats.qr)) text += " · " + stats.failed + " not checked";
    }
    pillText.textContent = text;
    let color = "#00c3ff";
    if (!stats.urls && !stats.qr && stats.failed && !checking) color = COLORS.gray;
    else if (high) color = COLORS.red;
    else if (med) color = COLORS.amber;
    else if (stats.finished && !checking) color = COLORS.green;
    pillDot.style.background = color;

    while (itemsEl.firstChild) itemsEl.removeChild(itemsEl.firstChild);
    if (!risks.length) {
      const empty = document.createElement("div");
      empty.className = "empty";
      empty.textContent = (!stats.urls && !stats.qr && stats.failed && !checking)
        ? "The local API did not answer. Items were not checked."
        : "No warning signs found in the checked items.";
      itemsEl.appendChild(empty);
      return;
    }
    risks.slice(0, 30).forEach(function (r) {
      const item = document.createElement("div");
      item.className = "item";
      const row = document.createElement("div");
      row.className = "row";
      const chip = document.createElement("span");
      chip.className = "chip";
      chip.style.color = COLORS[r.category] || COLORS.gray;
      chip.textContent = r.label;
      const kind = document.createElement("span");
      kind.className = "kind";
      kind.textContent = r.kind;
      row.appendChild(chip);
      row.appendChild(kind);
      const payload = document.createElement("div");
      payload.className = "payload";
      payload.textContent = r.payload;
      item.appendChild(row);
      item.appendChild(payload);
      if (r.detail) {
        const msg = document.createElement("div");
        msg.className = "msg";
        msg.textContent = r.detail;
        item.appendChild(msg);
      }
      itemsEl.appendChild(item);
    });
  }

  function addRisk(kind, category, label, payload, detail) {
    if (category !== "amber" && category !== "red") return;
    const key = category + "|" + payload;
    if (riskKeys.has(key)) return;
    riskKeys.add(key);
    risks.push({ kind: kind, category: category, label: label, payload: payload, detail: detail || "" });
  }

  function detailFor(result) {
    const titles = (result.flags || []).map(function (f) { return f.title; }).filter(Boolean);
    if (titles.length) return titles.slice(0, 3).join("; ");
    return result.message || "";
  }

  // ------------------------------------------------------------ marks on items

  function markAnchor(anchor, result) {
    if (!anchor || !anchor.isConnected || markedAnchors.has(anchor)) return;
    if (result.category !== "amber" && result.category !== "red") return;
    markedAnchors.add(anchor);
    const color = COLORS[result.category];
    const mark = document.createElement("qrshield-mark");
    const root = mark.attachShadow({ mode: "open" });
    applyCss(root, ":host{display:inline-block;vertical-align:middle;margin:0 3px;font:700 10.5px/1 'Segoe UI',system-ui,sans-serif}" +
      "span{display:inline-block;padding:2px 6px;border-radius:999px;border:1px solid " + color + ";color:" + color + ";background:#0f1319;white-space:nowrap}");
    const pill = document.createElement("span");
    pill.textContent = result.label;
    root.appendChild(pill);
    mark.title = "QRShield: " + (detailFor(result) || result.label);
    try {
      anchor.insertAdjacentElement("afterend", mark);
      marks.push(mark);
    } catch (e) { /* ignore detached anchors */ }
  }

  function markImage(img, result) {
    if (!img || !img.isConnected || !result) return;
    if (result.category !== "green" && result.category !== "amber" && result.category !== "red") return;
    for (let i = 0; i < styledImgs.length; i++) {
      if (styledImgs[i].img === img) return;
    }
    styledImgs.push({ img: img, outline: img.style.outline, outlineOffset: img.style.outlineOffset, borderRadius: img.style.borderRadius });
    img.style.outline = "3px solid " + (COLORS[result.category] || COLORS.gray);
    img.style.outlineOffset = "2px";
    img.style.borderRadius = "4px";
  }

  // --------------------------------------------------------------- URL scanning

  function enqueueUrl(raw, kind, anchor) {
    if (stopped) return;
    let u;
    try { u = new URL(raw, location.href); } catch (e) { return; }
    if (u.protocol !== "http:" && u.protocol !== "https:") return;
    const href = u.href;
    if (href.length > 4096) return;
    let st = urlState.get(href);
    if (st) {
      if (kind === "Link") st.kind = "Link";
      if (anchor) {
        st.anchors.push(anchor);
        if (st.result) markAnchor(anchor, st.result);
      }
      return;
    }
    if (urlState.size >= MAX_URLS) return;
    st = { kind: kind, anchors: anchor ? [anchor] : [], result: null, done: false };
    urlState.set(href, st);
    urlQueue.push(href);
    ensurePanel();
    updatePanel();
    if (urlQueue.length >= URL_BATCH) flushUrls();
    else if (!flushTimer) flushTimer = setTimeout(flushUrls, FLUSH_MS);
  }

  function flushUrls() {
    if (flushTimer) { clearTimeout(flushTimer); flushTimer = null; }
    if (stopped || !urlQueue.length) { updatePanel(); return; }
    const batch = urlQueue.splice(0, URL_BATCH);
    if (urlQueue.length && !flushTimer) flushTimer = setTimeout(flushUrls, FLUSH_MS);
    chrome.runtime.sendMessage({ type: "qrs_scan_urls", urls: batch.slice() }, function (results) {
      if (stopped) return;
      const ok = Array.isArray(results);
      batch.forEach(function (href, i) {
        const st = urlState.get(href);
        if (!st || st.done) return;
        st.done = true;
        stats.finished++;
        const res = ok ? results[i] : null;
        if (!res) { stats.failed++; return; }
        st.result = res;
        stats.urls++;
        if (res.category === "gray") { stats.failed++; return; }
        if (res.category === "amber" || res.category === "red") {
          addRisk(st.kind, res.category, res.label, href, detailFor(res));
          st.anchors.forEach(function (a) { markAnchor(a, res); });
        }
      });
      updatePanel();
    });
  }

  function observeAnchor(a) {
    if (!a || !a.href || anchorsSeen.has(a)) return;
    if (!/^https?:/i.test(a.href)) return;
    anchorsSeen.add(a);
    if (urlObserver) urlObserver.observe(a);
  }

  // -------------------------------------------------------------- QR image scan

  function observeImage(img) {
    if (!img || imgsSeen.has(img)) return;
    const src = img.currentSrc || img.src || "";
    if (!src || !/^(https?:|data:image\/|blob:)/i.test(src)) return;
    imgsSeen.add(img);
    if (imgObserver) imgObserver.observe(img);
  }

  function imageUsable(img) {
    if (!img.naturalWidth || !img.naturalHeight) return false;
    if (img.naturalWidth < 48 || img.naturalHeight < 48) return false;
    if (img.naturalWidth > 4000 || img.naturalHeight > 4000) return false;
    return img.naturalWidth * img.naturalHeight <= 16000000;
  }

  function queueImage(img) {
    if (stopped || qrStarted >= MAX_IMAGES) return;
    const src = img.currentSrc || img.src || "";
    if (!src) return;
    if (img.complete) {
      if (!imageUsable(img)) return;
      runQr(img, src);
    } else {
      img.addEventListener("load", function () {
        if (stopped || !imageUsable(img)) return;
        runQr(img, img.currentSrc || img.src || src);
      }, { once: true });
    }
  }

  function runQr(img, src) {
    if (stopped || qrStarted >= MAX_IMAGES) return;
    qrStarted++;
    qrQueue.push({ img: img, src: src });
    ensurePanel();
    updatePanel();
    pumpQr();
  }

  function prepareSrc(src) {
    if (!/^blob:/i.test(src)) return Promise.resolve(src);
    return fetch(src).then(function (r) { return r.blob(); }).then(function (b) {
      return new Promise(function (resolve, reject) {
        const fr = new FileReader();
        fr.onload = function () { resolve(fr.result); };
        fr.onerror = function () { reject(new Error("read failed")); };
        fr.readAsDataURL(b);
      });
    });
  }

  function pumpQr() {
    while (!stopped && qrActive < 2 && qrQueue.length) {
      const job = qrQueue.shift();
      qrActive++;
      prepareSrc(job.src).then(function (url) {
        return new Promise(function (resolve) {
          chrome.runtime.sendMessage({ type: "qrs_scan_qr", url: url }, function (res) { resolve(res); });
        });
      }).catch(function () { return null; }).then(function (res) {
        if (!stopped) {
          try { finishQr(job, res); } catch (e) { /* ignore */ }
        }
        qrActive--;
        pumpQr();
      });
    }
  }

  function finishQr(job, res) {
    stats.finished++;
    if (!res || res.rate_limited) { stats.failed++; updatePanel(); return; }
    if (!res.qr) { updatePanel(); return; }
    stats.qr++;
    markImage(job.img, res);
    (res.codes || []).forEach(function (c) {
      if (c.category === "amber" || c.category === "red") {
        addRisk("QR code", c.category, c.label, c.payload, detailFor(c));
      }
    });
    updatePanel();
  }

  // -------------------------------------------------------------- text URL scan

  function checkTextNode(node) {
    if (stopped || urlState.size >= MAX_URLS) return;
    const text = node.nodeValue;
    if (!text || text.length < 8 || text.indexOf("http") === -1) return;
    const parent = node.parentElement;
    if (!parent || parent.isContentEditable) return;
    const tag = parent.tagName;
    if (tag === "SCRIPT" || tag === "STYLE" || tag === "NOSCRIPT" || tag === "TEXTAREA" || tag === "INPUT" || tag === "SELECT" || tag === "OPTION") return;
    if (parent.closest && parent.closest("[contenteditable='true'], [contenteditable='']")) return;
    const rect = parent.getBoundingClientRect();
    if (!rect || !rect.width || !rect.height) return;
    if (rect.bottom < -300 || rect.top > (window.innerHeight || 800) + 300) return;
    TEXT_URL_RE.lastIndex = 0;
    let m;
    while ((m = TEXT_URL_RE.exec(text))) {
      const raw = m[0].replace(/[.,;:!?)\]}>'"]+$/, "");
      if (raw.length >= 8 && raw.length <= 4096) enqueueUrl(raw, "URL in text", null);
    }
  }

  function scanTextRoot(root) {
    if (stopped || !root) return;
    if (root.nodeType === 3) { checkTextNode(root); return; }
    if (root.nodeType !== 1) return;
    if (root.tagName === "QRSHIELD-PANEL" || root.tagName === "QRSHIELD-MARK") return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    let node;
    let budget = 3000;
    while ((node = walker.nextNode()) && budget-- > 0) checkTextNode(node);
  }

  // ------------------------------------------------------------ page observation

  function scanRoot(root) {
    if (!root || root.nodeType !== 1) return;
    const tag = root.tagName;
    if (tag === "QRSHIELD-PANEL" || tag === "QRSHIELD-MARK") return;
    if (tag === "A") observeAnchor(root);
    if (tag === "IMG") observeImage(root);
    if (root.querySelectorAll) {
      let list = root.querySelectorAll("a[href]");
      for (let i = 0; i < list.length; i++) observeAnchor(list[i]);
      list = root.querySelectorAll("img");
      for (let i = 0; i < list.length; i++) observeImage(list[i]);
    }
    scheduleText(root);
  }

  function scheduleText(root) {
    if (root) pendingRoots.add(root);
    if (textTimer) return;
    textTimer = setTimeout(function () {
      textTimer = null;
      const roots = Array.from(pendingRoots);
      pendingRoots.clear();
      roots.forEach(scanTextRoot);
    }, 250);
  }

  function onDomMutations(mutations) {
    if (stopped) return;
    for (let i = 0; i < mutations.length; i++) {
      const m = mutations[i];
      if (m.type === "childList") {
        for (let j = 0; j < m.addedNodes.length; j++) {
          const n = m.addedNodes[j];
          if (n.nodeType === 1) scanRoot(n);
          else if (n.nodeType === 3 && n.parentElement) scanTextRoot(n);
        }
      } else if (m.type === "attributes" && m.target) {
        if (m.target.tagName === "IMG" && m.attributeName === "src") {
          imgsSeen.delete(m.target);
          observeImage(m.target);
        } else if (m.target.tagName === "A" && m.attributeName === "href") {
          anchorsSeen.delete(m.target);
          observeAnchor(m.target);
        }
      }
    }
  }

  function initObservers() {
    urlObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        const a = entry.target;
        urlObserver.unobserve(a);
        enqueueUrl(a.href, "Link", a);
      });
    }, { rootMargin: "300px" });
    imgObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        const img = entry.target;
        imgObserver.unobserve(img);
        queueImage(img);
      });
    }, { rootMargin: "300px" });

    const anchors = document.querySelectorAll("a[href]");
    for (let i = 0; i < anchors.length; i++) observeAnchor(anchors[i]);
    const images = document.querySelectorAll("img");
    for (let i = 0; i < images.length; i++) observeImage(images[i]);
    scanTextRoot(document.body || document.documentElement);

    domObserver = new MutationObserver(onDomMutations);
    domObserver.observe(document.documentElement, {
      childList: true, subtree: true, attributes: true, attributeFilter: ["src", "href"]
    });
  }

  function stop() {
    stopped = true;
    started = false;
    window.__qrshieldPageScan = false;
    if (urlObserver) urlObserver.disconnect();
    if (imgObserver) imgObserver.disconnect();
    if (domObserver) domObserver.disconnect();
    if (flushTimer) { clearTimeout(flushTimer); flushTimer = null; }
    if (textTimer) { clearTimeout(textTimer); textTimer = null; }
    marks.forEach(function (m) { try { m.remove(); } catch (e) { /* ignore */ } });
    styledImgs.forEach(function (s) {
      try {
        s.img.style.outline = s.outline;
        s.img.style.outlineOffset = s.outlineOffset;
        s.img.style.borderRadius = s.borderRadius;
      } catch (e) { /* ignore */ }
    });
    if (panelHost) { try { panelHost.remove(); } catch (e) { /* ignore */ } }
    panelHost = null;
  }

  function start() {
    if (started) return;
    started = true;
    stopped = false;
    chrome.storage.onChanged.addListener(function (changes, area) {
      if (area !== "local" || !changes.qrs_settings) return;
      const next = changes.qrs_settings.newValue || {};
      if (!next.autoScan && started) stop();
    });
    if (document.body) initObservers();
    else document.addEventListener("DOMContentLoaded", initObservers, { once: true });
  }

  chrome.storage.local.get(["qrs_settings"], function (res) {
    settings = Object.assign(settings, (res && res.qrs_settings) || {});
    if (!settings.autoScan) {
      window.__qrshieldPageScan = false;
      return;
    }
    start();
  });
})();
