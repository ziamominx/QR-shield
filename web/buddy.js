/* QRShield Buddy: one inline SVG character with CSS-animated states.
   States: idle, scanning, safe, suspicious, danger, error, celebrate.
   The state always comes from a real engine result, never at random. */
(function () {
  const STATES = ["idle", "scanning", "safe", "suspicious", "danger", "error", "celebrate"];

  let uid = 0;
  function svg(state, cls) {
    if (!STATES.includes(state)) state = "idle";
    uid += 1;
    const gid = "bBody" + uid;
    return `
<svg class="buddy ${cls || ""}" data-state="${state}" viewBox="0 0 160 165" role="img" aria-label="QRShield Buddy: ${state}">
  <defs>
    <linearGradient id="${gid}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="var(--b1)"/>
      <stop offset="0.55" stop-color="var(--b2)"/>
      <stop offset="1" stop-color="var(--b3)"/>
    </linearGradient>
  </defs>
  <circle class="buddy-glow" cx="80" cy="86" r="44"/>
  <ellipse class="buddy-shadow" cx="80" cy="152" rx="34" ry="6"/>
  <circle class="scan-rings" cx="80" cy="86" r="62"/>
  <g class="buddy-body">
    <circle class="buddy-tip-ring" cx="80" cy="22" r="7"/>
    <line class="buddy-antenna" x1="80" y1="42" x2="80" y2="26"/>
    <circle class="buddy-tip" cx="80" cy="22" r="6"/>
    <rect class="buddy-foot" x="52" y="126" width="22" height="16" rx="8"/>
    <rect class="buddy-foot" x="86" y="126" width="22" height="16" rx="8"/>
    <rect class="buddy-arm" x="20" y="80" width="18" height="34" rx="9" transform="rotate(18 29 97)"/>
    <rect class="buddy-arm" x="122" y="80" width="18" height="34" rx="9" transform="rotate(-18 131 97)"/>
    <rect class="buddy-shell" x="34" y="38" width="92" height="94" rx="34" fill="url(#${gid})"/>
    <rect class="buddy-visor" x="46" y="58" width="68" height="44" rx="21"/>
    <g class="eye-wrap"><g class="pupil"><circle class="eye" cx="66" cy="79" r="8.5"/></g></g>
    <g class="eye-wrap"><g class="pupil"><circle class="eye" cx="94" cy="79" r="8.5"/></g></g>
    <circle class="cheek" cx="53" cy="93" r="5"/>
    <circle class="cheek" cx="107" cy="93" r="5"/>
    <line class="scanline" x1="54" y1="73" x2="106" y2="73"/>
    <path class="mouth m-smile" d="M70 96 Q80 105 90 96"/>
    <path class="mouth m-worry" d="M71 101 Q80 95 89 101"/>
    <path class="mouth m-stop" d="M72 99 L88 99"/>
    <g class="badge badge-ok">
      <circle cx="122" cy="42" r="17" fill="var(--green)" class="badge-bg"/>
      <path d="M114 42.5 L120 48.5 L130.5 36.5" class="badge-mark"/>
    </g>
    <g class="badge badge-warn">
      <circle cx="122" cy="42" r="17" fill="var(--amber)" class="badge-bg"/>
      <path d="M122 33 L122 44" class="badge-mark"/>
      <circle cx="122" cy="50.5" r="2.6" fill="#081018"/>
    </g>
    <g class="badge badge-danger">
      <circle cx="122" cy="42" r="17" fill="var(--red)" class="badge-bg"/>
      <path d="M115 35 L129 49 M129 35 L115 49" class="badge-mark"/>
    </g>
    <g class="badge badge-err">
      <circle cx="122" cy="42" r="17" fill="var(--gray)" class="badge-bg"/>
      <path d="M116 37 Q122 31 127 37 Q127 42 122 44 L122 46" class="badge-mark"/>
      <circle cx="122" cy="51" r="2.5" fill="#081018"/>
    </g>
    <path class="sparkle" d="M24 34 l3 7 7 3 -7 3 -3 7 -3 -7 -7 -3 7 -3 z"/>
    <path class="sparkle" d="M140 70 l2.4 5.6 5.6 2.4 -5.6 2.4 -2.4 5.6 -2.4 -5.6 -5.6 -2.4 5.6 -2.4 z" style="animation-delay:.4s"/>
    <path class="sparkle" d="M30 112 l2 4.6 4.6 2 -4.6 2 -2 4.6 -2 -4.6 -4.6 -2 4.6 -2 z" style="animation-delay:.75s"/>
  </g>
</svg>`;
  }

  const SPEECH_LANG = { en: "en-IN", hi: "hi-IN", mr: "mr-IN" };

  function speak(text, lang) {
    try {
      if (!("speechSynthesis" in window) || !text) return false;
      window.speechSynthesis.cancel();
      const utter = new SpeechSynthesisUtterance(text);
      utter.lang = SPEECH_LANG[lang] || "en-IN";
      utter.rate = 0.95;
      window.speechSynthesis.speak(utter);
      return true;
    } catch (e) {
      return false;
    }
  }

  // ---------------------------------------------------------- eye tracking
  // White eyes look strongly toward the pointer. Without a pointer (touch), they drift slowly.
  const MAX_X = 5.4, MAX_Y = 3.8, REACH = 190;
  let pointer = null;
  let lastMove = 0;
  let eyesStarted = false;
  const eyePos = new WeakMap();

  function eyesAllowed() {
    if (document.body && document.body.classList.contains("no-anim")) return false;
    return !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }

  function setPupils(svg, x, y) {
    const list = svg.querySelectorAll(".pupil");
    const value = "translate(" + x.toFixed(2) + " " + y.toFixed(2) + ")";
    for (let i = 0; i < list.length; i++) list[i].setAttribute("transform", value);
  }

  function tick(now) {
    const svgs = document.querySelectorAll("svg.buddy");
    const allowed = eyesAllowed();
    if (pointer && !pointer.mouse && now - lastMove > 1400) pointer = null;
    for (let i = 0; i < svgs.length; i++) {
      const svg = svgs[i];
      if (!allowed) {
        if (eyePos.get(svg) !== "off") { setPupils(svg, 0, 0); eyePos.set(svg, "off"); }
        continue;
      }
      const r = svg.getBoundingClientRect();
      if (r.width < 2 || r.height < 2) continue;
      const cx = r.left + r.width * 0.5;
      const cy = r.top + r.height * (80 / 165);
      let tx, ty;
      if (pointer) {
        const dx = pointer.x - cx, dy = pointer.y - cy;
        const dist = Math.sqrt(dx * dx + dy * dy) || 1;
        const amount = Math.min(1, dist / REACH);
        tx = (dx / dist) * MAX_X * amount;
        ty = (dy / dist) * MAX_Y * amount;
      } else {
        tx = Math.sin(now / 1600) * 2.4;
        ty = Math.sin(now / 2300 + 1) * 1.3;
      }
      const prev = eyePos.get(svg);
      let px = prev && typeof prev === "object" ? prev.x : 0;
      let py = prev && typeof prev === "object" ? prev.y : 0;
      px += (tx - px) * 0.24;
      py += (ty - py) * 0.24;
      eyePos.set(svg, { x: px, y: py });
      setPupils(svg, px, py);
    }
    requestAnimationFrame(tick);
  }

  function trackPointer(e) {
    pointer = { x: e.clientX, y: e.clientY, mouse: e.pointerType === "mouse" || e.pointerType === "pen" };
    lastMove = performance.now();
  }

  function startEyes() {
    if (eyesStarted) return;
    eyesStarted = true;
    window.addEventListener("pointermove", trackPointer, { passive: true });
    window.addEventListener("pointerdown", trackPointer, { passive: true });
    document.addEventListener("mouseleave", function () { pointer = null; });
    window.addEventListener("blur", function () { pointer = null; });
    requestAnimationFrame(tick);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", startEyes);
  else startEyes();

  window.QSBuddy = { STATES, svg, speak };
})();
