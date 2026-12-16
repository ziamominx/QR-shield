/* Minimal QRShield Buddy for the extension popup. Same character, compact inline SVG. */
(function () {
  function svg(state) {
    if (["idle", "scanning", "safe", "suspicious", "danger", "error"].indexOf(state) === -1) state = "idle";
    const gid = "b" + Math.random().toString(36).slice(2, 8);
    const mouth = state === "safe" ? "M70 96 Q80 105 90 96" : state === "danger" ? "M72 99 L88 99" : state === "suspicious" || state === "error" ? "M71 101 Q80 95 89 101" : "M72 99 L88 99";
    const badge = state === "safe"
      ? '<circle cx="122" cy="42" r="17" fill="#3ce6ac"/><path d="M114 42.5 L120 48.5 L130.5 36.5" fill="none" stroke="#081018" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
      : state === "suspicious"
        ? '<circle cx="122" cy="42" r="17" fill="#fdb022"/><path d="M122 33 L122 44" stroke="#081018" stroke-width="4.5" stroke-linecap="round"/><circle cx="122" cy="50.5" r="2.6" fill="#081018"/>'
        : state === "danger"
          ? '<circle cx="122" cy="42" r="17" fill="#f04459"/><path d="M115 35 L129 49 M129 35 L115 49" stroke="#081018" stroke-width="4.5" stroke-linecap="round"/>'
          : state === "error"
            ? '<circle cx="122" cy="42" r="17" fill="#8b95a5"/><path d="M116 37 Q122 31 127 37 Q127 42 122 44 L122 46" fill="none" stroke="#081018" stroke-width="4.5" stroke-linecap="round"/><circle cx="122" cy="51" r="2.5" fill="#081018"/>'
            : "";
    const scan = state === "scanning" ? '<line x1="54" y1="73" x2="106" y2="73" stroke="#7fe3ff" stroke-width="3" stroke-linecap="round"><animate attributeName="y1" values="66;92;66" dur="1.2s" repeatCount="indefinite"/><animate attributeName="y2" values="66;92;66" dur="1.2s" repeatCount="indefinite"/></line>' : "";
    return '<svg class="buddy" data-state="' + state + '" viewBox="0 0 160 165" role="img" aria-label="QRShield Buddy: ' + state + '">' +
      '<defs><linearGradient id="' + gid + '" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7fe3ff"/><stop offset="0.55" stop-color="#2aa7e8"/><stop offset="1" stop-color="#0f6fb5"/></linearGradient></defs>' +
      '<ellipse cx="80" cy="152" rx="34" ry="6" fill="rgba(0,0,0,.45)"/>' +
      '<g class="body"><line x1="80" y1="42" x2="80" y2="26" stroke="#2aa7e8" stroke-width="4" stroke-linecap="round"/><circle cx="80" cy="22" r="6" fill="#7fe3ff"/>' +
      '<rect x="52" y="126" width="22" height="16" rx="8" fill="#0f6fb5"/><rect x="86" y="126" width="22" height="16" rx="8" fill="#0f6fb5"/>' +
      '<rect x="34" y="38" width="92" height="94" rx="34" fill="url(#' + gid + ')" stroke="rgba(255,255,255,.35)" stroke-width="1.5"/>' +
      '<rect x="46" y="58" width="68" height="44" rx="21" fill="#0a1220" stroke="rgba(255,255,255,.16)" stroke-width="1.5"/>' +
      '<circle cx="66" cy="79" r="7.5" fill="#eaf7ff"/><circle cx="94" cy="79" r="7.5" fill="#eaf7ff"/>' +
      scan + '<path d="' + mouth + '" fill="none" stroke="#eaf7ff" stroke-width="4" stroke-linecap="round"/>' + badge + "</g></svg>";
  }
  window.QSBuddy = { svg: svg };
})();
