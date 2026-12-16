/* QRShield web app: hash-routed single page app using the QRShield API. */
(function () {
  "use strict";
  const { t, setLang, getLang } = window.QSI18n;
  const Buddy = window.QSBuddy;
  const API = "/api/v1";
  const REPO = "https://github.com/ziamominx/QR-shield";
  const ALLOWED_TYPES = ["image/png", "image/jpeg", "image/jpg", "image/webp", "image/bmp"];
  const MAX_UPLOAD = 5 * 1024 * 1024;
  const MAX_LOCAL_HISTORY = 100;
  const DEFAULT_SETTINGS = { language: "en", text_size: "normal", high_contrast: false, buddy_animations: true, voice: false, notifications: true };
  const LANG_NAMES = { en: "English", hi: "हिंदी", mr: "मराठी" };

  const ICONS = {
    shield: '<svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 2 5 6v9c0 7 4.7 12.2 11 15 6.3-2.8 11-8 11-15V6L16 2Z" fill="#00C3FF"/><path d="M10.5 16.2l3.6 3.6 7.4-7.8" fill="none" stroke="#04121c" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    qr: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM20 14v.01M14 20h3M20 17v4"/></svg>',
    link: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.1.1l3-3a5 5 0 0 0-7.1-7.1l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.1-.1l-3 3a5 5 0 0 0 7.1 7.1l1.7-1.7"/></svg>',
    upload: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 16V4M7 9l5-5 5 5"/><path d="M4 16v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/></svg>',
    camera: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 8h3l1.5-2.5h7L17 8h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z"/><circle cx="12" cy="13.5" r="3.4"/></svg>',
    check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>',
    alert: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3 2.5 20h19L12 3z"/><path d="M12 10v4.5M12 17.5v.01"/></svg>',
    eye: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>',
    lock: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="10" width="16" height="10" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/></svg>',
    route: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="6" cy="19" r="2.5"/><circle cx="18" cy="5" r="2.5"/><path d="M8.5 19H14a4 4 0 0 0 0-8h-4a4 4 0 0 1 0-8h5.5"/></svg>',
    heart: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20s-7-4.6-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.4-7 10-7 10z"/></svg>',
    spark: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3z"/><path d="M19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8L19 16z"/></svg>',
    bars: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 20V10M12 20V4M19 20v-7"/></svg>',
    home: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 11 12 3l9 8"/><path d="M5 10v10h14V10"/></svg>',
    history: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5M12 7v5l3 2"/></svg>',
    settings: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.6 1.6 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.6 1.6 0 0 0-1.8-.3 1.6 1.6 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.6 1.6 0 0 0-1-1.5 1.6 1.6 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.6 1.6 0 0 0 .3-1.8 1.6 1.6 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.6 1.6 0 0 0 1.5-1 1.6 1.6 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.6 1.6 0 0 0 1.8.3h.1a1.6 1.6 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.6 1.6 0 0 0 1 1.5 1.6 1.6 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.6 1.6 0 0 0-.3 1.8v.1a1.6 1.6 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.6 1.6 0 0 0-1.5 1z"/></svg>',
    logout: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="M16 17l5-5-5-5M21 12H9"/></svg>'
  };

  // ------------------------------------------------------------------ state
  const state = {
    settings: Object.assign({}, DEFAULT_SETTINGS, loadJSON("qs_settings", {})),
    token: localStorage.getItem("qs_token") || "",
    user: null,
    authMode: "login"
  };

  function loadJSON(key, fallback) {
    try { const raw = localStorage.getItem(key); return raw ? JSON.parse(raw) : fallback; } catch (e) { return fallback; }
  }
  function saveJSON(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* storage full or blocked */ }
  }
  function esc(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  function toast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toast._id);
    toast._id = setTimeout(function () { el.hidden = true; }, 3200);
  }

  function applySettings() {
    const s = state.settings;
    setLang(s.language || "en");
    document.body.classList.toggle("large-text", s.text_size === "large");
    document.body.classList.toggle("high-contrast", !!s.high_contrast);
    document.body.classList.toggle("no-anim", !s.buddy_animations);
    if (document.body.classList.contains("no-anim")) {
      if (glowEl) glowEl.classList.add("off");
      $all(".reveal").forEach(function (el) { el.classList.add("is-in"); });
    }
  }

  // -------------------------------------------------------------------- api
  async function api(path, opts) {
    opts = opts || {};
    const headers = {};
    if (state.token) headers["Authorization"] = "Bearer " + state.token;
    let body;
    if (opts.form) body = opts.form;
    else if (opts.body !== undefined) { headers["Content-Type"] = "application/json"; body = JSON.stringify(opts.body); }
    let res;
    try {
      res = await fetch(API + path, { method: opts.method || "GET", headers: headers, body: body });
    } catch (e) {
      throw { code: "network", message: t("err.network") };
    }
    let data = {};
    try { data = await res.json(); } catch (e) { /* empty body */ }
    if (!res.ok) {
      const err = data && data.error ? data.error : { code: "http_" + res.status, message: t("err.generic") };
      err.status = res.status;
      throw err;
    }
    return data;
  }

  function clearAuth() {
    state.token = "";
    state.user = null;
    localStorage.removeItem("qs_token");
  }

  // ---------------------------------------------------------------- history
  function localHistory() { return loadJSON("qs_history", []); }

  function pushLocal(entry) {
    const items = localHistory();
    entry.id = "l" + Date.now() + Math.random().toString(36).slice(2, 6);
    entry.created_at = entry.created_at || new Date().toISOString();
    items.unshift(entry);
    saveJSON("qs_history", items.slice(0, MAX_LOCAL_HISTORY));
  }

  async function getHistory() {
    if (state.token) {
      try {
        const data = await api("/history?limit=200");
        return { items: data.items || [], total: data.total || 0, cloud: true };
      } catch (err) {
        if (err.status === 401) clearAuth();
      }
    }
    const items = localHistory();
    return { items: items, total: items.length, cloud: false };
  }

  function recordScan(report, scanType) {
    if (report.saved) {
      if (state.settings.notifications) toast(t("history.savedCloud"));
      return;
    }
    pushLocal({
      scan_type: scanType,
      payload_type: report.payload_type || "",
      payload: String(report.payload || "").slice(0, 500),
      category: report.category,
      label: report.label,
      score: report.score,
      summary: report.message || "",
      created_at: report.created_at
    });
    if (state.settings.notifications) toast(t("history.saved"));
  }

  function recordQr(report) {
    if (report.saved) {
      if (state.settings.notifications) toast(t("history.savedCloud"));
      return;
    }
    (report.codes || []).forEach(function (code) {
      pushLocal({
        scan_type: "qr", payload_type: code.payload_type || "", payload: String(code.payload || "").slice(0, 500),
        category: code.category, label: code.label, score: code.score, summary: code.message || "", created_at: code.created_at
      });
    });
    if (state.settings.notifications) toast(t("history.saved"));
  }

  // ---------------------------------------------------------------- header
  function header(path) {
    const active = function (p) { return path === p ? "active" : ""; };
    const items = [
      ["#/", t("nav.home"), active("/")],
      ["#/app", t("nav.dashboard"), active("/app")],
      ["#/scan/qr", t("nav.qr"), active("/scan/qr")],
      ["#/scan/url", t("nav.url"), active("/scan/url")],
      ["#/history", t("nav.history"), active("/history")],
      ["#/settings", t("nav.settings"), active("/settings")]
    ].map(function (it) { return '<a href="' + it[0] + '" class="' + it[2] + '">' + esc(it[1]) + "</a>"; }).join("");
    const options = ["en", "hi", "mr"].map(function (l) {
      return '<option value="' + l + '"' + (getLang() === l ? " selected" : "") + ">" + LANG_NAMES[l] + "</option>";
    }).join("");
    return '<header class="site-header"><div class="shell header-inner">' +
      '<a class="brand" href="#/">' + ICONS.shield + "<span>QRShield</span></a>" +
      '<nav class="nav" id="main-nav" aria-label="Main">' + items + "</nav>" +
      '<div class="header-right">' +
      '<button class="nav-toggle" id="nav-toggle" aria-label="' + esc(t("nav.menu")) + '" aria-expanded="false">☰</button>' +
      '<select class="lang-select" id="lang-select" aria-label="' + esc(t("settings.language")) + '">' + options + "</select>" +
      "</div></div></header>";
  }

  function footer() {
    return '<footer class="site-footer"><div class="shell row between">' +
      '<div><strong style="color:var(--ink)">QRShield</strong> · ' + esc(t("brand.tag")) + "</div>" +
      '<div class="row"><a href="' + REPO + '/blob/main/docs/PROJECT_REPORT.md" target="_blank" rel="noopener">' + esc(t("landing.report")) + "</a>" +
      '<a href="' + REPO + '" target="_blank" rel="noopener">' + esc(t("landing.github")) + "</a></div>" +
      '</div><div class="shell small dim mt-8">' + esc(t("landing.footer")) + "</div></footer>";
  }

  // --------------------------------------------------------------- landing
  function landing() {
    const fData = [
      [ICONS.qr, "f1"], [ICONS.bars, "f2"], [ICONS.eye, "f3"], [ICONS.spark, "f4"], [ICONS.route, "f5"], [ICONS.lock, "f6"]
    ];
    const f = fData.map(function (x, i) {
      return '<article class="card feature feature-' + (i + 1) + '">' +
        '<div class="feature-top"><div class="feature-icon">' + x[0] + '</div><span class="feature-num">0' + (i + 1) + "</span></div>" +
        "<h3>" + esc(t("landing." + x[1] + "t")) + "</h3><p>" + esc(t("landing." + x[1] + "b")) + "</p></article>";
    }).join("");
    const steps = ["s1", "s2", "s3", "s4"].map(function (k, i) {
      return '<div class="step"><div class="step-top"><div class="step-num">0' + (i + 1) + '</div><span class="step-dot" aria-hidden="true"></span></div><h3>' + esc(t("landing." + k + "t")) + "</h3><p>" + esc(t("landing." + k + "b")) + "</p></div>";
    }).join("");
    const extSteps = ["e1", "e2", "e3", "e4"].map(function (k) {
      return '<li><strong>' + esc(t("landing." + k + "t")) + "</strong><span>" + esc(t("landing." + k + "b")) + "</span></li>";
    }).join("");
    const ticker = fData.map(function (x) {
      return '<span class="ticker-item">' + x[0] + "<span>" + esc(t("landing." + x[1] + "t")) + "</span></span>";
    }).join('<span class="ticker-sep" aria-hidden="true">✦</span>');
    return '<div class="page landing">' +
      '<section class="hero">' +
        '<div class="hero-copy">' +
          '<span class="eyebrow"><span class="dot"></span>' + esc(t("landing.eyebrow")) + "</span>" +
          "<h1>" + esc(t("landing.h1")) + "</h1>" +
          '<p class="lead">' + esc(t("landing.lead")) + "</p>" +
          '<div class="hero-actions"><a class="btn btn-primary btn-lg" href="#/scan/qr">' + ICONS.qr + esc(t("landing.ctaQr")) + '</a><a class="btn btn-lg" href="#/scan/url">' + ICONS.link + esc(t("landing.ctaUrl")) + "</a></div>" +
          '<div class="hero-points"><span>' + ICONS.check + esc(t("landing.p1")) + "</span><span>" + ICONS.check + esc(t("landing.p2")) + "</span><span>" + ICONS.check + esc(t("landing.p3")) + "</span></div>" +
        "</div>" +
        '<div class="hero-visual">' +
          '<div class="hero-rings" aria-hidden="true"><span></span><span></span><span></span></div>' +
          '<div class="float-card fc-a"><span class="fc-dot" style="background:var(--green)"></span>' + esc(t("landing.floatA")) + "</div>" +
          '<div class="float-card fc-b"><span class="fc-dot" style="background:var(--cyan)"></span>' + esc(t("landing.floatB")) + "</div>" +
          '<div class="buddy-stage">' +
            '<div class="stage-dots" aria-hidden="true"><i></i><i></i><i></i></div>' +
            '<div class="buddy-wrap">' + Buddy.svg("idle", "qs-landing-buddy") + "</div>" +
            '<div class="stage-bubble">' + esc(t("landing.bubble")) + "</div>" +
            '<div class="stage-chips"><span class="chip cat-green">' + esc(t("cat.green")) + '</span><span class="chip cat-amber">' + esc(t("cat.amber")) + '</span><span class="chip cat-red">' + esc(t("cat.red")) + '</span><span class="chip cat-gray">' + esc(t("cat.gray")) + "</span></div>" +
          "</div>" +
        "</div>" +
      "</section>" +

      '<section class="ticker" aria-hidden="true"><div class="ticker-track">' + ticker + '<span class="ticker-sep">✦</span>' + ticker + '<span class="ticker-sep">✦</span></div></section>' +

      '<section class="section feat-section"><div class="section-head"><h2>' + esc(t("landing.featH")) + "</h2><p>" + esc(t("landing.featL")) + '</p></div><div class="bento">' + f + "</div></section>" +

      '<section class="section how-section"><div class="section-head"><h2>' + esc(t("landing.howH")) + "</h2></div><div class=\"steps\">" + steps + "</div></section>" +

      '<section class="section"><div class="card ext-card"><div class="ext-copy"><div class="ext-badges"><span class="chip">Chrome</span><span class="chip">Edge</span></div><h2>' + esc(t("landing.extH")) + "</h2><p>" + esc(t("landing.extL")) + '</p><a class="btn btn-primary btn-lg" href="/downloads/qrshield-extension.zip" download>' + ICONS.upload + esc(t("landing.extBtn")) + '</a><p class="small dim mt-16">' + esc(t("landing.extNote")) + '</p></div><ol class="ext-steps">' + extSteps + "</ol></div></section>" +

      '<section class="section"><div class="section-head"><h2>' + esc(t("landing.resH")) + "</h2><p>" + esc(t("landing.resL")) + "</p></div>" +
        '<div class="card stats-band">' +
          '<div class="stat-block"><div class="stat-num">0.985</div><div class="stat-label">' + esc(t("landing.r1")) + "</div></div>" +
          '<div class="stat-block"><div class="stat-num">0.935</div><div class="stat-label">' + esc(t("landing.r2")) + "</div></div>" +
          '<div class="stat-block"><div class="stat-num">88,207</div><div class="stat-label">' + esc(t("landing.r3")) + "</div></div>" +
          '<div class="stat-block"><div class="stat-num">9,718</div><div class="stat-label">' + esc(t("landing.r4")) + "</div></div>" +
          '<div class="stat-foot"><span class="small dim">' + esc(t("landing.resNote")) + '</span><a class="btn btn-sm" href="' + REPO + '/blob/main/docs/PROJECT_REPORT.md" target="_blank" rel="noopener">' + ICONS.bars + esc(t("landing.report")) + "</a></div>" +
        "</div></section>" +

      '<div class="cta-band"><div class="cta-glow" aria-hidden="true"></div><div class="cta-copy"><h2>' + esc(t("landing.ctaH")) + "</h2><p>" + esc(t("landing.ctaB")) + '</p></div><div class="row"><a class="btn btn-primary btn-lg" href="#/scan/qr">' + ICONS.qr + esc(t("landing.ctaQr")) + '</a><a class="btn btn-lg" href="#/scan/url">' + ICONS.link + esc(t("landing.ctaUrl")) + "</a></div></div>" +
      "</div>";
  }

  // ------------------------------------------------------------- dashboard
  function dashboardPage() {
    return '<div class="page"><div class="page-head"><div><h1 style="font-size:clamp(1.8rem,3.4vw,2.6rem)">' + esc(t("dash.title")) + "</h1></div>" +
      '<div class="row"><a class="btn btn-primary btn-sm" href="#/scan/qr">' + ICONS.qr + esc(t("dash.quickQr")) + '</a><a class="btn btn-sm" href="#/scan/url">' + ICONS.link + esc(t("dash.quickUrl")) + "</a></div></div>" +
      '<div id="dash-root"><p class="muted">' + esc(t("common.loading")) + "</p></div></div>";
  }

  function statCard(num, label, cls) {
    return '<div class="card stat-card ' + (cls || "") + '"><div class="stat-num">' + num + '</div><div class="stat-label">' + esc(label) + "</div></div>";
  }

  function historyRow(item, opts) {
    opts = opts || {};
    const typeLabel = item.scan_type === "qr" ? t("type.qr") : item.scan_type === "url" ? t("type.url") : t("type.payload");
    const when = item.created_at ? new Date(item.created_at).toLocaleString(getLang() === "en" ? "en-IN" : getLang() === "hi" ? "hi-IN" : "mr-IN") : "";
    return '<div class="list-item">' +
      '<span class="chip cat-' + esc(item.category) + '">' + esc(t("cat." + item.category)) + "</span>" +
      '<div class="li-main"><div class="li-payload" title="' + esc(item.payload) + '">' + esc(item.payload) + "</div>" +
      '<div class="li-meta">' + esc(typeLabel) + " · " + esc(item.payload_type || "") + (when ? " · " + esc(when) : "") + (item.summary ? " · " + esc(item.summary) : "") + "</div></div>" +
      (opts.deletable ? '<button class="btn btn-sm btn-danger" data-delete="' + esc(item.id) + '">' + esc(t("common.delete")) + "</button>" : "") +
      "</div>";
  }

  async function loadDashboard() {
    const root = $("#dash-root");
    if (!root) return;
    const hist = await getHistory();
    const items = hist.items;
    const count = function (fn) { return items.filter(fn).length; };
    const total = items.length;
    const c = {
      qr: count(function (i) { return i.scan_type === "qr"; }),
      url: count(function (i) { return i.scan_type === "url"; }),
      payload: count(function (i) { return i.scan_type === "payload"; }),
      green: count(function (i) { return i.category === "green"; }),
      amber: count(function (i) { return i.category === "amber"; }),
      red: count(function (i) { return i.category === "red"; })
    };
    const hasAlert = c.red > 0;
    const who = state.user ? (state.user.display_name || state.user.email) : "";
    const greeting = (hasAlert ? t("buddy.alert") : t("buddy.greet"));
    const recent = items.slice(0, 5).map(function (i) { return historyRow(i); }).join("");
    root.innerHTML =
      '<div class="card card-strong mb-16"><div class="greeting"><div class="buddy-wrap sm">' + Buddy.svg(hasAlert ? "suspicious" : "safe") + "</div>" +
        '<div><div class="row"><span class="chip cat-' + (hasAlert ? "amber" : "green") + '">' + esc(t("dash.ready")) + "</span>" +
        (who ? '<span class="chip">' + esc(t("settings.welcome", { name: who })) + "</span>" : "") + "</div>" +
        '<p class="mt-8" style="margin-bottom:4px;color:var(--ink);font-size:1.08rem">' + esc(greeting) + "</p>" +
        '<p class="small" style="margin:0">' + esc(t("dash.readyD")) + "</p></div></div></div>" +

      (state.settings.notifications ? '<div class="alert ' + (hasAlert ? "alert-red" : "alert-green") + ' mb-16">' + ICONS.alert + "<div>" + esc(hasAlert ? t("dash.alertRed", { n: c.red }) : t("dash.alertGreen")) + "</div></div>" : "") +

      '<div class="stats-grid mb-16">' +
        statCard(total, t("dash.total")) + statCard(c.qr, t("dash.qr")) + statCard(c.url + c.payload, t("dash.url")) +
        statCard(c.green, t("dash.green"), "c-green") + statCard(c.amber, t("dash.amber"), "c-amber") + statCard(c.red, t("dash.red"), "c-red") +
      "</div>" +
      '<p class="small dim mb-16">' + esc(hist.cloud ? t("dash.cloudNote") : t("dash.localNote")) + "</p>" +

      '<h2 style="font-size:1.3rem">' + esc(t("dash.quick")) + "</h2>" +
      '<div class="quick-actions mb-16">' +
        '<a class="quick-card" href="#/scan/qr"><div class="feature-icon">' + ICONS.qr + '</div><div><strong>' + esc(t("dash.quickQr")) + '</strong><div class="small muted">' + esc(t("dash.quickQrD")) + "</div></div></a>" +
        '<a class="quick-card" href="#/scan/url"><div class="feature-icon">' + ICONS.link + '</div><div><strong>' + esc(t("dash.quickUrl")) + '</strong><div class="small muted">' + esc(t("dash.quickUrlD")) + "</div></div></a>" +
      "</div>" +

      '<div class="row between mb-16"><h2 style="font-size:1.3rem;margin:0">' + esc(t("dash.recent")) + '</h2><a class="small" href="#/history">' + esc(t("dash.viewAll")) + " →</a></div>" +
      (recent ? '<div class="list">' + recent + "</div>" :
        '<div class="empty"><div class="buddy-wrap sm">' + Buddy.svg("idle") + '</div><p style="margin:0">' + esc(t("dash.empty")) + '</p><div class="row mt-16" style="justify-content:center"><a class="btn btn-primary btn-sm" href="#/scan/qr">' + esc(t("history.emptyCta")) + "</a></div></div>");
    initMotion();
  }

  // ----------------------------------------------------------- result views
  function pct(v) { return Math.round(Number(v) * 100) + "%"; }

  function metricRow(name, value, tone) {
    const w = Math.max(1, Math.min(100, Number(value) * 100));
    return '<div class="metric-row"><span class="m-name">' + esc(name) + '</span><div class="bar ' + (tone || "") + '"><span style="width:' + w + '%"></span></div><span class="m-val">' + esc(Number(value).toFixed(3)) + "</span></div>";
  }

  function flagsCard(flags, title) {
    const list = (flags || []).length
      ? flags.map(function (f) {
          return '<div class="flag-item"><span class="chip sev-' + esc(f.severity) + '">' + esc(f.severity) + '</span><div><div class="flag-title">' + esc(f.title) + '</div><div class="flag-detail">' + esc(f.detail) + "</div></div></div>";
        }).join("")
      : '<p class="small muted" style="margin:0">' + esc(t("scan.noFlags")) + "</p>";
    return '<div class="card mt-16"><h3>' + esc(title || t("scan.flags")) + "</h3>" + list + "</div>";
  }

  function resultHero(category, buddyMessage, titleText, subtitle) {
    return '<div class="result-hero cat-' + esc(category) + '">' +
      '<div class="buddy-wrap">' + Buddy.svg(BuddyState(category)) + "</div>" +
      '<div><div class="result-label">' + esc(t("cat." + category)) + "</div>" +
      '<div class="result-title">' + esc(buddyMessage) + "</div>" +
      '<p class="result-msg">' + esc(subtitle || t("cat.summary." + category)) + "</p></div></div>";
  }
  function BuddyState(category) {
    return { green: "safe", amber: "suspicious", red: "danger", gray: "error" }[category] || "error";
  }

  function scoresCard(ua) {
    let html = '<div class="card mt-16"><h3>' + esc(t("scan.scores")) + "</h3>";
    html += metricRow(t("scan.model"), ua.model_probability, ua.model_probability >= ua.thresholds.high_risk ? "red" : ua.model_probability >= ua.thresholds.suspicious ? "amber" : "green");
    html += metricRow(t("scan.rule"), ua.rule_probability, ua.rule_probability >= 0.5 ? "red" : ua.rule_probability > 0 ? "amber" : "green");
    html += metricRow(t("scan.total"), ua.score, ua.score >= ua.thresholds.high_risk ? "red" : ua.score >= ua.thresholds.suspicious ? "amber" : "green");
    html += '<div class="row small dim mt-8"><span>' + esc(t("scan.suspAt")) + ": " + esc(ua.thresholds.suspicious) + "</span><span>" + esc(t("scan.highAt")) + ": " + esc(ua.thresholds.high_risk) + "</span></div></div>";
    return html;
  }

  function reasonsDetails(ua) {
    if (!ua || !ua.reasons || !ua.reasons.length) return "";
    const max = Math.max.apply(null, ua.reasons.map(function (r) { return Math.abs(r.contribution); })) || 1;
    const rows = ua.reasons.map(function (r) {
      const w = Math.max(4, Math.round(Math.abs(r.contribution) / max * 100));
      const tone = r.direction === "raises" ? "red" : "lower";
      return '<div class="metric-row"><span class="m-name mono" style="font-size:.78rem">' + esc(r.feature) + '</span><div class="bar ' + tone + '"><span style="width:' + w + '%"></span></div><span class="m-val">' + (r.contribution > 0 ? "+" : "") + esc(r.contribution.toFixed(2)) + "</span></div>";
    }).join("");
    return '<details class="more"><summary>' + esc(t("scan.details")) + '</summary><div class="mt-8">' + rows + "</div></details>";
  }

  function resultBlock(r) {
    let html = "";
    const ua = r.url_analysis;
    const pa = r.payload_analysis && r.payload_analysis.kind !== "url" ? r.payload_analysis : null;
    if (ua) html += scoresCard(ua);
    if (pa) {
      const fields = pa.fields || {};
      const keys = Object.keys(fields);
      html += '<div class="card mt-16"><h3>' + esc(t("scan.fields")) + "</h3>" + (keys.length
        ? '<dl class="kv">' + keys.map(function (k) { return "<dt>" + esc(k) + "</dt><dd>" + esc(fields[k] || "(empty)") + "</dd>"; }).join("") + "</dl>"
        : '<p class="small muted" style="margin:0">(no fields)</p>') + "</div>";
    }
    html += flagsCard(r.flags);
    if (pa) {
      if (pa.kind === "upi" || pa.kind === "crypto") html += '<div class="note danger">' + ICONS.alert + "<div>" + esc(t("scan.notePayment")) + "</div></div>";
      if (["risky_scheme", "sms", "phone", "email"].indexOf(pa.kind) !== -1) html += '<div class="note info">' + ICONS.eye + "<div>" + esc(t("scan.noteAction")) + "</div></div>";
    }
    if (r.payload_type === "url") {
      html += '<div class="card mt-16"><h3>' + esc(t("scan.payload")) + '</h3><div class="payload-box">' + esc(r.payload) + '</div><div class="note info">' + ICONS.lock + "<div>" + esc(t("scan.noteLink")) + "</div></div>" +
        '<div class="row mt-16"><button class="btn btn-sm" type="button" data-redirect="' + esc(r.payload) + '">' + ICONS.route + esc(t("scan.redirectBtn")) + '</button></div><div class="redirect-out mt-8"></div></div>';
    } else {
      html += '<div class="card mt-16"><h3>' + esc(t("scan.payload")) + '</h3><dl class="kv"><dt>' + esc(t("scan.type")) + "</dt><dd>" + esc(r.payload_type) + '</dd></dl><div class="payload-box mt-8">' + esc(r.payload) + "</div></div>";
    }
    html += reasonsDetails(ua);
    return html;
  }

  function bindRedirectButtons(root) {
    $all("[data-redirect]", root).forEach(function (btn) {
      btn.addEventListener("click", async function () {
        const out = btn.closest(".card").querySelector(".redirect-out");
        btn.disabled = true;
        const old = btn.innerHTML;
        btn.innerHTML = '<span class="spinner"></span>' + esc(t("scan.redirecting"));
        out.innerHTML = "";
        try {
          const res = await api("/scan/redirect", { method: "POST", body: { url: btn.getAttribute("data-redirect") } });
          const chain = res.chain || [];
          out.innerHTML = '<dl class="kv"><dt>' + esc(t("scan.hops")) + "</dt><dd>" + esc(res.hops) + "</dd>" +
            "<dt>" + esc(t("scan.status")) + "</dt><dd>" + esc(res.status == null ? "—" : res.status) + "</dd>" +
            "<dt>" + esc(t("scan.final")) + "</dt><dd>" + esc(res.final_url || "") + "</dd></dl>" +
            '<div class="payload-box mt-8">' + chain.map(esc).join("<br>→ ") + "</div>" +
            (res.note ? '<div class="note">' + esc(res.note) + "</div>" : "");
        } catch (err) {
          out.innerHTML = '<div class="note warn">' + ICONS.alert + "<div>" + esc(t("scan.noRedirectErr", { msg: err.message || t("err.generic") })) + "</div></div>";
        } finally {
          btn.disabled = false;
          btn.innerHTML = old;
        }
      });
    });
  }

  function errorView(err) {
    const msg = (err && err.buddy && err.buddy.message) || (err && err.message) || t("err.generic");
    return resultHero("gray", msg, t("cat.gray"));
  }

  function speakIfEnabled(message) {
    if (state.settings.voice && message) Buddy.speak(message, getLang());
  }

  function placeholder(html) {
    return '<div class="card" style="text-align:center;padding:28px"><div class="buddy-wrap sm">' + Buddy.svg("idle") + '</div><p class="small" style="margin:0">' + esc(html) + "</p></div>";
  }

  function scanningView(text) {
    return '<div class="card scanning-box"><div class="buddy-wrap sm">' + Buddy.svg("scanning") + '</div><p style="margin:0;color:var(--ink)"><span class="spinner"></span> ' + esc(text) + "</p></div>";
  }

  // -------------------------------------------------------------- QR scanner
  function scanQrPage() {
    return '<div class="page"><div class="page-head"><div><h1 style="font-size:clamp(1.8rem,3.4vw,2.6rem)">' + esc(t("scan.qrTitle")) + '</h1><p class="lead" style="margin:0">' + esc(t("scan.qrLead")) + "</p></div></div>" +
      '<div class="scan-grid">' +
        '<div class="card card-strong">' +
          '<label class="dropzone" id="dropzone">' +
            '<input type="file" id="qr-file" accept="image/png,image/jpeg,image/webp,image/bmp" aria-label="' + esc(t("scan.drop")) + '">' +
            '<div class="dz-icon">' + ICONS.upload + "</div>" +
            '<h3 style="margin-bottom:4px">' + esc(t("scan.drop")) + '</h3><p class="small" style="margin:0">' + esc(t("scan.dropSub")) + "</p>" +
          "</label>" +
          '<div class="row between mt-16">' +
            '<label class="btn btn-sm" for="qr-camera">' + ICONS.camera + esc(t("scan.camera")) + "</label>" +
            '<input type="file" id="qr-camera" accept="image/*" capture="environment" hidden>' +
            '<span class="small dim">' + esc(t("scan.noteLink")) + "</span>" +
          "</div>" +
        "</div>" +
        '<div id="qr-output">' + placeholder(t("landing.bubble")) + "</div>" +
      "</div></div>";
  }

  function bindQrPage() {
    const input = $("#qr-file"), cam = $("#qr-camera"), dz = $("#dropzone");
    if (!input) return;
    input.addEventListener("change", function () { if (input.files && input.files[0]) handleQrFile(input.files[0]); });
    if (cam) cam.addEventListener("change", function () { if (cam.files && cam.files[0]) handleQrFile(cam.files[0]); });
    if (dz) {
      ["dragenter", "dragover"].forEach(function (ev) { dz.addEventListener(ev, function (e) { e.preventDefault(); dz.classList.add("drag"); }); });
      ["dragleave", "drop"].forEach(function (ev) { dz.addEventListener(ev, function (e) { e.preventDefault(); dz.classList.remove("drag"); }); });
      dz.addEventListener("drop", function (e) {
        const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
        if (file) handleQrFile(file);
      });
    }
  }

  function localError(code, message) { return { code: code, message: message }; }

  async function handleQrFile(file) {
    const out = $("#qr-output");
    if (!out) return;
    const typeOk = ALLOWED_TYPES.indexOf((file.type || "").toLowerCase()) !== -1 || /\.(png|jpe?g|webp|bmp)$/i.test(file.name || "");
    if (!typeOk) { out.innerHTML = errorView(localError("bad_type", t("err.imageType"))); return; }
    if (file.size > MAX_UPLOAD) { out.innerHTML = errorView(localError("too_large", t("err.imageSize"))); return; }
    let previewUrl = "";
    try { previewUrl = URL.createObjectURL(file); } catch (e) { previewUrl = ""; }
    out.innerHTML = '<div class="card"><img class="preview-img" alt="QR image preview" src="' + esc(previewUrl) + '"></div>' + scanningView(t("scan.scanningQr"));
    const fd = new FormData();
    fd.append("file", file, file.name || "qr.png");
    try {
      const report = await api("/scan/qr?lang=" + encodeURIComponent(getLang()), { method: "POST", form: fd });
      renderQrReport(report, previewUrl);
    } catch (err) {
      out.innerHTML = '<div class="card"><img class="preview-img" alt="QR image preview" src="' + esc(previewUrl) + '"></div>' + errorView(err);
    }
  }

  function renderQrReport(report, previewUrl) {
    const out = $("#qr-output");
    if (!out) return;
    let html = "";
    if (previewUrl) html += '<div class="card mb-16" style="text-align:center"><img class="preview-img" alt="QR image preview" src="' + esc(previewUrl) + '"></div>';
    html += resultHero(report.category, report.buddy.message);
    html += '<div class="row small dim mb-16"><span>' + esc(t("scan.codes", { n: report.count })) + "</span><span>·</span><span>" + esc(t("scan.strategy")) + ": " + esc(report.strategy) + " (" + esc(report.attempts) + " " + esc(t("scan.attempts")) + ")</span></div>";
    (report.codes || []).forEach(function (code, i) {
      html += '<div class="code-block">' + ((report.codes.length > 1) ? '<h3>QR ' + (i + 1) + ' <span class="chip cat-' + esc(code.category) + '">' + esc(t("cat." + code.category)) + "</span></h3>" : "") + resultBlock(code) + "</div>";
    });
    out.innerHTML = html;
    initMotion();
    bindRedirectButtons(out);
    recordQr(report);
    speakIfEnabled(report.buddy.message);
  }

  // ------------------------------------------------------------- URL scanner
  function scanUrlPage() {
    return '<div class="page"><div class="page-head"><div><h1 style="font-size:clamp(1.8rem,3.4vw,2.6rem)">' + esc(t("scan.urlTitle")) + '</h1><p class="lead" style="margin:0">' + esc(t("scan.urlLead")) + "</p></div></div>" +
      '<form id="url-form" class="card card-strong" novalidate>' +
        '<div class="field"><label for="url-input">' + esc(t("scan.urlLabel")) + '</label><input class="input mono" id="url-input" name="url" type="text" inputmode="url" autocomplete="off" spellcheck="false" maxlength="4096" placeholder="' + esc(t("scan.urlPh")) + '"></div>' +
        '<label class="check"><input type="checkbox" id="url-redirects"> ' + esc(t("scan.redirects")) + "</label>" +
        '<div class="row mt-16"><button class="btn btn-primary" type="submit" id="url-submit">' + ICONS.link + esc(t("scan.check")) + "</button></div>" +
      '</form><div id="url-output" class="mt-16">' + placeholder(t("scan.noteLink")) + "</div></div>";
  }

  function bindUrlPage() {
    const form = $("#url-form");
    if (!form) return;
    form.addEventListener("submit", async function (e) {
      e.preventDefault();
      const input = $("#url-input"), out = $("#url-output"), btn = $("#url-submit");
      const url = (input.value || "").trim();
      if (!url) { input.focus(); out.innerHTML = errorView(localError("empty", t("scan.urlLabel"))); return; }
      btn.disabled = true;
      out.innerHTML = scanningView(t("scan.checking"));
      try {
        const report = await api("/scan/url?lang=" + encodeURIComponent(getLang()), {
          method: "POST", body: { url: url, check_redirects: $("#url-redirects").checked }
        });
        renderUrlReport(report);
      } catch (err) {
        out.innerHTML = errorView(err);
      } finally {
        btn.disabled = false;
      }
    });
  }

  function redirectSummary(r) {
    if (r.redirects && !r.redirects.error && r.redirects.chain) {
      const rd = r.redirects;
      return '<div class="card mt-16"><h3>' + esc(t("scan.redirectsTitle")) + '</h3><dl class="kv"><dt>' + esc(t("scan.hops")) + "</dt><dd>" + esc(rd.hops) + "</dd><dt>" + esc(t("scan.status")) + "</dt><dd>" + esc(rd.status == null ? "—" : rd.status) + '</dd><dt>' + esc(t("scan.final")) + "</dt><dd>" + esc(rd.final_url || "") + '</dd></dl><div class="payload-box mt-8">' + (rd.chain || []).map(esc).join("<br>→ ") + "</div>" + (rd.note ? '<div class="note">' + esc(rd.note) + "</div>" : "") + "</div>";
    }
    if (r.redirects && r.redirects.error) {
      return '<div class="note warn">' + ICONS.alert + "<div>" + esc(t("scan.noRedirectErr", { msg: r.redirects.error })) + "</div></div>";
    }
    return "";
  }

  function renderUrlReport(report) {
    const out = $("#url-output");
    if (!out) return;
    out.innerHTML = resultHero(report.category, report.buddy.message) + resultBlock(report) + redirectSummary(report);
    initMotion();
    bindRedirectButtons(out);
    recordScan(report, "url");
    speakIfEnabled(report.buddy.message);
  }

  // ----------------------------------------------------------------- history
  function historyPage() {
    return '<div class="page"><div class="page-head"><div><h1 style="font-size:clamp(1.8rem,3.4vw,2.6rem)">' + esc(t("history.title")) + '</h1><p class="lead" style="margin:0">' + esc(t("history.lead")) + "</p></div>" +
      '<div class="row"><select class="input" id="history-filter" aria-label="' + esc(t("history.filter")) + '" style="width:auto"><option value="">' + esc(t("history.all")) + '</option><option value="green">' + esc(t("cat.green")) + '</option><option value="amber">' + esc(t("cat.amber")) + '</option><option value="red">' + esc(t("cat.red")) + '</option></select>' +
      '<button class="btn btn-sm btn-danger" id="history-clear" type="button">' + esc(t("history.clear")) + "</button></div></div>" +
      '<p class="small dim" id="history-note"></p><div id="history-root"><p class="muted">' + esc(t("common.loading")) + "</p></div></div>";
  }

  async function loadHistoryPage() {
    const root = $("#history-root");
    if (!root) return;
    const hist = await getHistory();
    const filterEl = $("#history-filter");
    const filter = filterEl ? filterEl.value : "";
    const noteEl = $("#history-note");
    if (noteEl) noteEl.textContent = hist.cloud ? t("history.cloudNote") : t("history.localNote");
    const items = hist.items.filter(function (i) { return !filter || i.category === filter; });
    if (state.token && !hist.cloud) { /* token expired: show local */ }
    root.innerHTML = items.length
      ? '<div class="list">' + items.map(function (i) { return historyRow(i, { deletable: true }); }).join("") + "</div>"
      : '<div class="empty"><div class="buddy-wrap sm">' + Buddy.svg("idle") + "</div><h3>" + esc(t("history.empty")) + '</h3><p>' + esc(t("history.emptyB")) + '</p><a class="btn btn-primary btn-sm" href="#/scan/qr">' + esc(t("history.emptyCta")) + "</a></div>";
    initMotion();
    const clearBtn = $("#history-clear");
    if (clearBtn) clearBtn.disabled = !items.length;
    $all("[data-delete]", root).forEach(function (btn) {
      btn.addEventListener("click", async function () {
        if (!window.confirm(t("history.confirmDelete"))) return;
        const id = btn.getAttribute("data-delete");
        try {
          if (hist.cloud) await api("/history?id=" + encodeURIComponent(id), { method: "DELETE" });
          else saveJSON("qs_history", localHistory().filter(function (i) { return String(i.id) !== String(id); }));
          toast(t("history.deleted"));
        } catch (err) { toast(err.message || t("err.generic")); }
        loadHistoryPage();
      });
    });
    if (filterEl && !filterEl.dataset.bound) {
      filterEl.dataset.bound = "1";
      filterEl.addEventListener("change", loadHistoryPage);
    }
    if (clearBtn && !clearBtn.dataset.bound) {
      clearBtn.dataset.bound = "1";
      clearBtn.addEventListener("click", async function () {
        if (!window.confirm(t("history.confirmClear"))) return;
        try {
          if (state.token) await api("/history", { method: "DELETE" });
          saveJSON("qs_history", []);
          toast(t("history.cleared"));
        } catch (err) { toast(err.message || t("err.generic")); }
        loadHistoryPage();
      });
    }
  }

  // ---------------------------------------------------------------- settings
  function toggleRow(id, title, desc, checked) {
    return '<div class="toggle-row"><div class="tr-text"><strong>' + esc(title) + "</strong><span>" + esc(desc) + '</span></div><label class="switch"><input type="checkbox" id="' + id + '"' + (checked ? " checked" : "") + ' aria-label="' + esc(title) + '"><span class="track"></span></label></div>';
  }

  function settingsPage() {
    const s = state.settings;
    const langOpts = ["en", "hi", "mr"].map(function (l) { return '<option value="' + l + '"' + (s.language === l ? " selected" : "") + ">" + LANG_NAMES[l] + "</option>"; }).join("");
    const account = state.user
      ? '<p style="color:var(--ink)">' + esc(t("settings.loggedIn", { email: state.user.email })) + '</p><div class="row"><button class="btn btn-sm" type="button" id="logout-btn">' + ICONS.logout + esc(t("settings.logout")) + '</button><button class="btn btn-sm btn-danger" type="button" id="clear-cloud-btn">' + esc(t("settings.clearCloud")) + "</button></div>"
      : '<div class="tabs" role="tablist"><button type="button" data-authmode="login" class="' + (state.authMode === "login" ? "active" : "") + '">' + esc(t("settings.login")) + '</button><button type="button" data-authmode="register" class="' + (state.authMode === "register" ? "active" : "") + '">' + esc(t("settings.register")) + "</button></div>" +
        '<form id="auth-form" novalidate>' +
          (state.authMode === "register" ? '<div class="field"><label for="auth-name">' + esc(t("settings.name")) + '</label><input class="input" id="auth-name" autocomplete="name" maxlength="80"></div>' : "") +
          '<div class="field"><label for="auth-email">' + esc(t("settings.email")) + '</label><input class="input" id="auth-email" type="email" autocomplete="email" required></div>' +
          '<div class="field"><label for="auth-password">' + esc(t("settings.password")) + '</label><input class="input" id="auth-password" type="password" autocomplete="' + (state.authMode === "register" ? "new-password" : "current-password") + '" minlength="8" maxlength="128" required><span class="small dim">' + esc(t("settings.passwordHint")) + "</span></div>" +
          '<button class="btn btn-primary btn-block" type="submit">' + esc(state.authMode === "login" ? t("settings.login") : t("settings.register")) + "</button>" +
        "</form>" +
        '<button class="btn btn-sm btn-block mt-16" type="button" id="auth-switch">' + esc(state.authMode === "login" ? t("settings.toRegister") : t("settings.toLogin")) + "</button>";

    return '<div class="page"><div class="page-head"><div><h1 style="font-size:clamp(1.8rem,3.4vw,2.6rem)">' + esc(t("settings.title")) + '</h1><p class="lead" style="margin:0">' + esc(t("settings.lead")) + "</p></div></div>" +
      '<div class="settings-grid">' +
        '<div class="card card-strong">' +
          "<h3>" + esc(t("settings.general")) + '</h3><div class="field"><label for="set-language">' + esc(t("settings.language")) + '</label><select class="input" id="set-language">' + langOpts + "</select></div>" +
          toggleRow("set-large", t("settings.large"), t("settings.largeD"), s.text_size === "large") +
          toggleRow("set-contrast", t("settings.contrast"), t("settings.contrastD"), !!s.high_contrast) +
          '<p class="small dim mt-8">' + esc(t("settings.langNote")) + "</p>" +
          '<div class="mt-24"><h3>' + esc(t("settings.buddy")) + "</h3>" +
          toggleRow("set-anim", t("settings.anim"), t("settings.animD"), !!s.buddy_animations) +
          toggleRow("set-voice", t("settings.voice"), t("settings.voiceD"), !!s.voice) +
          toggleRow("set-notify", t("settings.notify"), t("settings.notifyD"), !!s.notifications) + "</div>" +
          '<button class="btn btn-primary mt-16" type="button" id="save-settings">' + esc(t("settings.save")) + "</button>" +
        "</div>" +
        '<div><div class="card card-strong"><h3>' + esc(t("settings.account")) + '</h3><p class="small">' + esc(state.user ? (state.token ? t("history.cloudNote") : "") : t("settings.anon")) + '</p><p class="small">' + esc(t("settings.authNote")) + "</p>" + account + "</div>" +
          '<div class="card mt-16"><h3>' + esc(t("settings.data")) + '</h3><p class="small">' + esc(t("history.localNote")) + '</p><button class="btn btn-sm btn-danger" type="button" id="clear-local-btn">' + esc(t("settings.clearLocal")) + "</button></div></div>" +
      "</div></div>";
  }

  function collectSettings() {
    return {
      language: $("#set-language").value,
      text_size: $("#set-large").checked ? "large" : "normal",
      high_contrast: $("#set-contrast").checked,
      buddy_animations: $("#set-anim").checked,
      voice: $("#set-voice").checked,
      notifications: $("#set-notify").checked
    };
  }

  function bindSettingsPage() {
    const saveBtn = $("#save-settings");
    if (saveBtn) {
      saveBtn.addEventListener("click", async function () {
        state.settings = collectSettings();
        saveJSON("qs_settings", state.settings);
        applySettings();
        if (state.token) {
          try { await api("/settings", { method: "PUT", body: state.settings }); } catch (err) { /* local settings still apply */ }
        }
        toast(t("settings.saved"));
        render();
      });
    }
    $all("[data-authmode]").forEach(function (btn) {
      btn.addEventListener("click", function () { state.authMode = btn.getAttribute("data-authmode"); render(); });
    });
    const switchBtn = $("#auth-switch");
    if (switchBtn) switchBtn.addEventListener("click", function () { state.authMode = state.authMode === "login" ? "register" : "login"; render(); });
    const form = $("#auth-form");
    if (form) {
      form.addEventListener("submit", async function (e) {
        e.preventDefault();
        const email = $("#auth-email").value.trim(), password = $("#auth-password").value, nameEl = $("#auth-name");
        const endpoint = state.authMode === "register" ? "/auth/register" : "/auth/login";
        const body = { email: email, password: password };
        if (state.authMode === "register" && nameEl) body.display_name = nameEl.value.trim();
        try {
          const data = await api(endpoint, { method: "POST", body: body });
          state.token = data.token;
          state.user = data.user;
          localStorage.setItem("qs_token", data.token);
          try {
            const s = await api("/settings");
            if (s && s.settings) { state.settings = Object.assign({}, DEFAULT_SETTINGS, s.settings); saveJSON("qs_settings", state.settings); }
          } catch (err2) { /* defaults are fine */ }
          toast(t("settings.welcome", { name: data.user.display_name || data.user.email }));
          render();
        } catch (err) {
          toast(err.code === "invalid_credentials" ? t("settings.authFail") : (err.message || t("err.generic")));
        }
      });
    }
    const logoutBtn = $("#logout-btn");
    if (logoutBtn) {
      logoutBtn.addEventListener("click", async function () {
        try { await api("/auth/logout", { method: "POST" }); } catch (err) { /* ignore */ }
        clearAuth();
        toast(t("settings.loggedOut"));
        render();
      });
    }
    const clearCloud = $("#clear-cloud-btn");
    if (clearCloud) {
      clearCloud.addEventListener("click", async function () {
        if (!window.confirm(t("history.confirmClear"))) return;
        try { await api("/history", { method: "DELETE" }); toast(t("history.cleared")); } catch (err) { toast(err.message || t("err.generic")); }
      });
    }
    const clearLocal = $("#clear-local-btn");
    if (clearLocal) {
      clearLocal.addEventListener("click", function () {
        if (!window.confirm(t("history.confirmClear"))) return;
        saveJSON("qs_history", []);
        toast(t("history.cleared"));
      });
    }
  }

  // ----------------------------------------------------------- motion layer
  const finePointer = !!(window.matchMedia && window.matchMedia("(pointer: fine)").matches);
  let glowEl = null, scrollEl = null, pointerBound = false, revealObserver = null;
  let fxCanvas = null, fxCtx = null, fxPoints = [], fxCssW = 0, fxCssH = 0, fxStarted = false, fxMouseX = null, fxMouseY = null;

  function fxAllowed() {
    if (!fxCanvas || !motionAllowed() || !finePointer) return false;
    return window.innerWidth >= 760 && window.innerHeight > 420;
  }

  function fxResize() {
    if (!fxCanvas) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    fxCssW = window.innerWidth; fxCssH = window.innerHeight;
    fxCanvas.width = Math.max(1, Math.floor(fxCssW * dpr));
    fxCanvas.height = Math.max(1, Math.floor(fxCssH * dpr));
    fxCanvas.style.width = fxCssW + "px";
    fxCanvas.style.height = fxCssH + "px";
    fxCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const count = Math.min(52, Math.max(18, Math.round(fxCssW / 28)));
    fxPoints = [];
    for (let i = 0; i < count; i++) {
      fxPoints.push({
        x: Math.random() * fxCssW, y: Math.random() * fxCssH,
        vx: (Math.random() - 0.5) * 0.26, vy: (Math.random() - 0.5) * 0.26,
        r: 1 + Math.random() * 1.5,
        c: Math.random() > 0.65 ? "139,92,246" : "0,195,255",
        a: 0.22 + Math.random() * 0.34
      });
    }
  }

  function fxLoop() {
    requestAnimationFrame(fxLoop);
    if (!fxCanvas || document.hidden) return;
    const allowed = fxAllowed();
    fxCanvas.style.opacity = allowed ? "1" : "0";
    if (!allowed) { fxCtx.clearRect(0, 0, fxCssW, fxCssH); return; }
    fxCtx.clearRect(0, 0, fxCssW, fxCssH);
    const pts = fxPoints;
    for (let i = 0; i < pts.length; i++) {
      const p = pts[i];
      p.x += p.vx; p.y += p.vy;
      if (p.x < -24) p.x = fxCssW + 24; else if (p.x > fxCssW + 24) p.x = -24;
      if (p.y < -24) p.y = fxCssH + 24; else if (p.y > fxCssH + 24) p.y = -24;
      if (fxMouseX !== null) {
        const dx = fxMouseX - p.x, dy = fxMouseY - p.y;
        const d2 = dx * dx + dy * dy;
        if (d2 > 1 && d2 < 32000) { p.x += dx * 0.00045; p.y += dy * 0.00045; }
      }
      fxCtx.beginPath();
      fxCtx.arc(p.x, p.y, p.r, 0, 6.2832);
      fxCtx.fillStyle = "rgba(" + p.c + "," + p.a.toFixed(2) + ")";
      fxCtx.fill();
      for (let j = i + 1; j < pts.length; j++) {
        const q = pts[j];
        const ddx = p.x - q.x, ddy = p.y - q.y;
        const dist2 = ddx * ddx + ddy * ddy;
        if (dist2 < 15000) {
          fxCtx.strokeStyle = "rgba(0,195,255," + ((1 - dist2 / 15000) * 0.15).toFixed(3) + ")";
          fxCtx.lineWidth = 1;
          fxCtx.beginPath(); fxCtx.moveTo(p.x, p.y); fxCtx.lineTo(q.x, q.y); fxCtx.stroke();
        }
      }
      if (fxMouseX !== null) {
        const mdx = p.x - fxMouseX, mdy = p.y - fxMouseY;
        const md2 = mdx * mdx + mdy * mdy;
        if (md2 < 28000) {
          fxCtx.strokeStyle = "rgba(139,92,246," + ((1 - md2 / 28000) * 0.28).toFixed(3) + ")";
          fxCtx.lineWidth = 1;
          fxCtx.beginPath(); fxCtx.moveTo(p.x, p.y); fxCtx.lineTo(fxMouseX, fxMouseY); fxCtx.stroke();
        }
      }
    }
  }

  function fxSetup() {
    if (fxStarted) return;
    fxStarted = true;
    fxCanvas = document.createElement("canvas");
    fxCanvas.className = "fx-canvas";
    fxCanvas.setAttribute("aria-hidden", "true");
    document.body.appendChild(fxCanvas);
    fxCtx = fxCanvas.getContext("2d");
    if (!fxCtx) return;
    fxResize();
    window.addEventListener("resize", fxResize, { passive: true });
    requestAnimationFrame(fxLoop);
  }

  function motionAllowed() {
    if (document.body && document.body.classList.contains("no-anim")) return false;
    return !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }

  function updateScrollBar() {
    if (!scrollEl) return;
    const doc = document.documentElement;
    const max = doc.scrollHeight - window.innerHeight;
    const p = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
    scrollEl.style.transform = "scaleX(" + p.toFixed(4) + ")";
  }

  function bindPointerFX() {
    if (pointerBound) return;
    pointerBound = true;
    let pending = false, px = 0, py = 0, card = null;

    function resetCard(el) {
      el.style.removeProperty("--rx");
      el.style.removeProperty("--ry");
    }

    function frame() {
      pending = false;
      if (!motionAllowed()) return;
      if (glowEl) glowEl.style.transform = "translate3d(" + px + "px," + py + "px,0)";
      if (card) {
        const r = card.getBoundingClientRect();
        if (r.width && r.height) {
          const x = px - r.left, y = py - r.top;
          card.style.setProperty("--mx", x.toFixed(1) + "px");
          card.style.setProperty("--my", y.toFixed(1) + "px");
          if (card.classList.contains("tilt")) {
            card.style.setProperty("--rx", (((y / r.height) - 0.5) * -4.5).toFixed(2) + "deg");
            card.style.setProperty("--ry", (((x / r.width) - 0.5) * 5.5).toFixed(2) + "deg");
          }
        }
      }
    }

    document.addEventListener("pointermove", function (e) {
      if (e.pointerType && e.pointerType !== "mouse" && e.pointerType !== "pen") return;
      px = e.clientX; py = e.clientY;
      fxMouseX = px; fxMouseY = py;
      const t = e.target && e.target.closest ? e.target.closest(".card, .quick-card, .stat-card, .step, .buddy-stage, .cta-band, .list-item") : null;
      if (t !== card) {
        if (card) resetCard(card);
        card = t;
      }
      if (!pending) { pending = true; requestAnimationFrame(frame); }
    }, { passive: true });

    document.addEventListener("pointerout", function (e) {
      if (!card) return;
      if (e.relatedTarget && card.contains(e.relatedTarget)) return;
      resetCard(card);
      card = null;
    }, { passive: true });

    document.addEventListener("pointerdown", function (e) {
      if (!motionAllowed()) return;
      const t = e.target && e.target.closest ? e.target.closest(".btn, .quick-card, .tabs button, .nav a") : null;
      if (!t || t.disabled) return;
      const r = t.getBoundingClientRect();
      const d = Math.max(r.width, r.height) * 1.15;
      const ink = document.createElement("span");
      ink.className = "ripple-ink";
      ink.style.width = ink.style.height = d + "px";
      ink.style.left = (e.clientX - r.left - d / 2) + "px";
      ink.style.top = (e.clientY - r.top - d / 2) + "px";
      t.appendChild(ink);
      setTimeout(function () { if (ink.parentNode) ink.parentNode.removeChild(ink); }, 620);
    }, { passive: true });

    window.addEventListener("scroll", updateScrollBar, { passive: true });
    window.addEventListener("resize", updateScrollBar, { passive: true });
  }

  function initMotion() {
    bindPointerFX();
    fxSetup();
    const ok = motionAllowed();
    if (ok && finePointer) {
      if (!glowEl) {
        glowEl = document.createElement("div");
        glowEl.className = "cursor-glow";
        glowEl.setAttribute("aria-hidden", "true");
        document.body.appendChild(glowEl);
      }
      glowEl.classList.remove("off");
    } else if (glowEl) {
      glowEl.classList.add("off");
    }
    if (!scrollEl) {
      scrollEl = document.createElement("div");
      scrollEl.className = "scroll-bar";
      scrollEl.setAttribute("aria-hidden", "true");
      document.body.appendChild(scrollEl);
    }
    updateScrollBar();

    const targets = $all(".page > .hero, .page .card, .page .step, .page .quick-card, .page .list-item, .page .result-hero, .page > .cta-band, .page .section-head, .page .page-head, .page > .ticker");
    targets.forEach(function (el) {
      if (el.matches && el.matches(".feature, .stat-card, .step, .quick-card")) el.classList.add("tilt");
      if (!ok) return;
      el.classList.add("reveal");
      const parent = el.parentElement;
      const idx = parent ? Array.prototype.indexOf.call(parent.children, el) : 0;
      el.style.setProperty("--rd", (Math.min(Math.max(idx, 0), 6) * 65) + "ms");
    });
    if (revealObserver) { revealObserver.disconnect(); revealObserver = null; }
    if (!ok || !("IntersectionObserver" in window)) {
      targets.forEach(function (el) { el.classList.add("is-in"); });
      return;
    }
    revealObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-in");
          revealObserver.unobserve(entry.target);
        }
      });
    }, { threshold: 0.08, rootMargin: "0px 0px -6% 0px" });
    targets.forEach(function (el) { revealObserver.observe(el); });
  }

  // ------------------------------------------------------------------ router
  function notFound() {
    return '<div class="page"><div class="empty"><h1 style="font-size:1.6rem">404</h1><p>' + esc(t("err.generic")) + '</p><a class="btn btn-primary" href="#/">' + esc(t("nav.home")) + "</a></div></div>";
  }

  function bindHeader() {
    const sel = $("#lang-select");
    if (sel) {
      sel.addEventListener("change", async function () {
        state.settings.language = sel.value;
        saveJSON("qs_settings", state.settings);
        if (state.token) { try { await api("/settings", { method: "PUT", body: state.settings }); } catch (err) { /* ignore */ } }
        render();
      });
    }
    const toggle = $("#nav-toggle");
    if (toggle) {
      toggle.addEventListener("click", function () {
        const nav = $("#main-nav");
        const open = nav.classList.toggle("open");
        toggle.setAttribute("aria-expanded", open ? "true" : "false");
      });
    }
  }

  function render() {
    applySettings();
    const raw = location.hash.replace(/^#/, "") || "/";
    const path = raw.split("?")[0];
    let page;
    if (path === "/") page = landing();
    else if (path === "/app") page = dashboardPage();
    else if (path === "/scan/qr") page = scanQrPage();
    else if (path === "/scan/url") page = scanUrlPage();
    else if (path === "/history") page = historyPage();
    else if (path === "/settings") page = settingsPage();
    else page = notFound();
    document.getElementById("app").innerHTML = header(path) + '<main id="main" class="shell">' + page + "</main>" + footer();
    bindHeader();
    window.scrollTo(0, 0);
    initMotion();
    if (path === "/app") loadDashboard();
    else if (path === "/scan/qr") bindQrPage();
    else if (path === "/scan/url") bindUrlPage();
    else if (path === "/history") loadHistoryPage();
    else if (path === "/settings") bindSettingsPage();
  }

  async function bootstrap() {
    applySettings();
    if (state.token) {
      try {
        const me = await api("/auth/me");
        state.user = me.user;
        try {
          const s = await api("/settings");
          if (s && s.settings) { state.settings = Object.assign({}, DEFAULT_SETTINGS, s.settings); saveJSON("qs_settings", state.settings); }
        } catch (err2) { /* keep local settings */ }
      } catch (err) {
        if (err && err.status === 401) clearAuth();
      }
    }
    if (!location.hash) {
      history.replaceState(null, "", location.pathname + "#/");
    }
    render();
  }

  window.addEventListener("hashchange", render);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", bootstrap);
  else bootstrap();
})();
