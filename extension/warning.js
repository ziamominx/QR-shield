/* Warning page shown before a high-risk destination when link protection is on. */
(function () {
  "use strict";
  const params = new URLSearchParams(location.search);
  const tabId = Number(params.get("tabId")) || null;
  let prevUrl = "";
  const $ = function (id) { return document.getElementById(id); };

  function esc(v) {
    return String(v == null ? "" : v).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  $("back").addEventListener("click", goBack);
  $("close-tab").addEventListener("click", function () {
    if (tabId) chrome.tabs.remove(tabId);
    else window.close();
  });

  chrome.storage.session.get(["qrs_warning"], function (res) {
    const w = res && res.qrs_warning;
    if (!w || !w.url) {
      $("buddy").innerHTML = window.QSBuddy.svg("error");
      $("msg").textContent = "The warning details are no longer available. Return to safety.";
      return;
    }
    $("buddy").innerHTML = window.QSBuddy.svg("danger");
    $("msg").textContent = w.message || "This destination has strong indicators of a phishing or malicious destination.";
    prevUrl = w.prevUrl || "";
    $("url").textContent = w.url;
    $("flags").innerHTML = (w.flags || []).map(function (f) {
      return "<li>" + esc(f.title) + "<small>" + esc(f.detail) + "</small></li>";
    }).join("");
    $("continue").href = w.url;
    $("continue").addEventListener("click", function (e) {
      e.preventDefault();
      openTarget(w.url);
    });
  });

  function openTarget(url) {
    if (!tabId) { location.href = url; return; }
    // Let this navigation pass the warning check until the page finishes loading.
    chrome.storage.session.set({ qrs_bypass: { tabId: tabId, url: url, at: Date.now() } }, function () {
      chrome.tabs.update(tabId, { url: url });
    });
  }

  function goBack() {
    if (tabId && prevUrl) {
      chrome.tabs.update(tabId, { url: prevUrl });
    } else if (tabId) {
      chrome.tabs.goBack(tabId, function () {
        if (chrome.runtime.lastError) chrome.tabs.update(tabId, { url: "about:blank" });
      });
    } else {
      history.length > 1 ? history.back() : (location.href = "about:blank");
    }
  }
})();
