/* QRShield extension popup: manual URL checks against the QRShield API. */
(function () {
  "use strict";
  const DEFAULTS = { apiBase: "http://127.0.0.1:8000", protect: false, autoScan: false, lang: "en" };
  const $ = function (id) { return document.getElementById(id); };

  function getSettings() {
    return new Promise(function (resolve) {
      chrome.storage.local.get(["qrs_settings"], function (res) {
        resolve(Object.assign({}, DEFAULTS, (res && res.qrs_settings) || {}));
      });
    });
  }
  function saveSettings(s) {
    return new Promise(function (resolve) { chrome.storage.local.set({ qrs_settings: s }, resolve); });
  }
  function getRecent() {
    return new Promise(function (resolve) {
      chrome.storage.local.get(["qrs_recent"], function (res) { resolve((res && res.qrs_recent) || []); });
    });
  }
  function setRecent(list) {
    return new Promise(function (resolve) { chrome.storage.local.set({ qrs_recent: list.slice(0, 8) }, resolve); });
  }
  function setBuddy(state, msg) {
    $("buddy").innerHTML = window.QSBuddy.svg(state);
    $("buddy-msg").textContent = msg;
  }
  function esc(v) {
    return String(v == null ? "" : v).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  const STATE = { green: "safe", amber: "suspicious", red: "danger", gray: "error" };
  const COLORS = { green: "#3ce6ac", amber: "#fdb022", red: "#f04459", gray: "#8b95a5" };

  async function check(url, settings) {
    setBuddy("scanning", "Checking this link…");
    const resultEl = $("result");
    resultEl.hidden = true;
    $("scan-btn").disabled = true;
    try {
      const res = await fetch(settings.apiBase.replace(/\/+$/, "") + "/api/v1/scan/url?lang=" + encodeURIComponent(settings.lang), {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: url, check_redirects: false, save_history: false })
      });
      let data = {};
      try { data = await res.json(); } catch (e) { /* ignore */ }
      if (!res.ok) throw (data && data.error) || { message: "The QRShield service returned an error." };
      renderResult(data);
      const recent = await getRecent();
      recent.unshift({ payload: url, category: data.category, at: Date.now() });
      await setRecent(recent);
      renderRecent(recent);
    } catch (err) {
      setBuddy("error", "I could not complete the check. That does not mean the link is safe.");
      resultEl.hidden = false;
      resultEl.className = "result cat-gray";
      resultEl.innerHTML = '<div class="error">' + esc(err.message || "Cannot reach the QRShield API. Is the server running?") + "</div>";
    } finally {
      $("scan-btn").disabled = false;
    }
  }

  function renderResult(data) {
    const flags = (data.flags || []).slice(0, 4);
    const html = '<div class="cat-line"><span class="chip cat-' + esc(data.category) + '">' + esc(data.label) + '</span><span class="small muted">' + esc(data.payload_type || "") + "</span></div>" +
      '<p class="msg">' + esc(data.buddy ? data.buddy.message : data.message) + "</p>" +
      '<div class="payload">' + esc(data.payload) + "</div>" +
      (flags.length ? flags.map(function (f) { return '<div class="flag"><span class="sev ' + esc(f.severity) + '">' + esc(f.severity) + "</span><span>" + esc(f.title) + "</span></div>"; }).join("") : '<div class="small muted">' + esc(data.message) + "</div>") +
      (data.url_analysis ? '<div class="scores">model ' + Number(data.url_analysis.model_probability).toFixed(3) + " · rules " + Number(data.url_analysis.rule_probability).toFixed(3) + " · total " + Number(data.url_analysis.score).toFixed(3) + "</div>" : "");
    const resultEl = $("result");
    resultEl.hidden = false;
    resultEl.className = "result cat-" + data.category;
    resultEl.innerHTML = html;
    setBuddy(STATE[data.category] || "error", data.buddy ? data.buddy.message : data.message);
  }

  function renderRecent(items) {
    const list = $("recent-list");
    if (!items.length) { list.innerHTML = '<li style="cursor:default;border-style:dashed">No recent checks</li>'; return; }
    list.innerHTML = "";
    items.forEach(function (it) {
      const li = document.createElement("li");
      li.title = it.payload;
      li.innerHTML = '<span class="dot" style="background:' + (COLORS[it.category] || COLORS.gray) + '"></span><span class="url"></span>';
      li.querySelector(".url").textContent = it.payload;
      li.addEventListener("click", function () { $("url").value = it.payload; $("scan-form").dispatchEvent(new Event("submit", { cancelable: true })); });
      list.appendChild(li);
    });
  }

  async function init() {
    const settings = await getSettings();
    $("opt-api").value = settings.apiBase;
    $("opt-lang").value = settings.lang;
    $("opt-autoscan").checked = !!settings.autoScan;
    $("opt-protect").checked = !!settings.protect;
    $("open-web").href = settings.apiBase.replace(/\/+$/, "") + "/#/scan/url";
    setBuddy("idle", "Hi! Paste a link and I will check it for you.");
    renderRecent(await getRecent());

    const params = new URLSearchParams(location.search);
    const presetUrl = params.get("url");
    if (presetUrl) {
      $("url").value = presetUrl;
      check(presetUrl, settings);
    }

    $("scan-form").addEventListener("submit", function (e) {
      e.preventDefault();
      const url = $("url").value.trim();
      if (!url) { $("url").focus(); return; }
      getSettings().then(function (s) { check(url, s); });
    });

    $("settings-toggle").addEventListener("click", function () { $("settings").hidden = !$("settings").hidden; });

    $("opt-save").addEventListener("click", async function () {
      const s = await getSettings();
      s.apiBase = $("opt-api").value.trim().replace(/\/+$/, "") || DEFAULTS.apiBase;
      s.lang = $("opt-lang").value;
      const wantProtect = $("opt-protect").checked;
      const wantScan = $("opt-autoscan").checked;
      if (wantProtect || wantScan) {
        const granted = await new Promise(function (resolve) {
          chrome.permissions.request({ origins: ["http://*/*", "https://*/*"] }, function (ok) { resolve(ok); });
        });
        if (!granted) {
          $("opt-protect").checked = false;
          $("opt-autoscan").checked = false;
          s.protect = false;
          s.autoScan = false;
          alert("Permission was not granted, so automatic page checks and link warnings stay off.");
        } else {
          s.protect = wantProtect;
          s.autoScan = wantScan;
        }
      } else {
        s.protect = false;
        s.autoScan = false;
        try { chrome.permissions.remove({ origins: ["http://*/*", "https://*/*"] }, function () { void chrome.runtime.lastError; }); } catch (e) { /* ignore */ }
      }
      await saveSettings(s);
      $("open-web").href = s.apiBase + "/#/scan/url";
      setBuddy("safe", "Settings saved.");
    });

    $("clear-recent").addEventListener("click", async function () { await setRecent([]); renderRecent([]); });
  }
  document.addEventListener("DOMContentLoaded", init);
})();
