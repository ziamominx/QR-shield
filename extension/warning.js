/* Warning page shown before a high-risk destination when link protection is on. */
(function () {
  "use strict";
  const params = new URLSearchParams(location.search);
  const tabId = Number(params.get("tabId")) || null;
  const $ = function (id) { return document.getElementById(id); };

  function esc(v) {
    return String(v == null ? "" : v).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  chrome.storage.session.get(["qrs_warning"], function (res) {
    const w = res && res.qrs_warning;
    if (!w) {
      $("msg").textContent = "The warning details are no longer available. Return to safety.";
      $("back").addEventListener("click", goBack);
      return;
    }
    $("buddy").innerHTML = window.QSBuddy.svg("danger");
    $("msg").textContent = w.message || "This destination has strong indicators of a phishing or malicious destination.";
    $("url").textContent = w.url;
    $("flags").innerHTML = (w.flags || []).map(function (f) {
      return "<li>" + esc(f.title) + "<small>" + esc(f.detail) + "</small></li>";
    }).join("");
    $("continue").href = w.url;
    $("continue").addEventListener("click", function (e) {
      e.preventDefault();
      openTarget(w.url);
    });
    $("back").addEventListener("click", goBack);
    $("close-tab").addEventListener("click", function () {
      if (tabId) chrome.tabs.remove(tabId);
    });
  });

  function openTarget(url) {
    if (tabId) chrome.tabs.update(tabId, { url: url });
    else location.href = url;
  }

  function goBack() {
    if (tabId) {
      chrome.tabs.goBack(tabId, function () {
        if (chrome.runtime.lastError) chrome.tabs.update(tabId, { url: "about:blank" });
      });
    } else {
      history.length > 1 ? history.back() : (location.href = "about:blank");
    }
  }
})();
