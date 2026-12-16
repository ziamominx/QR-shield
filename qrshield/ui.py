"""Visual layer for QRShield: theme CSS and HTML component builders."""
from __future__ import annotations

import math
from html import escape
from pathlib import Path

import streamlit as st

from .rules import rule_weight

_CSS_PATH = Path(__file__).with_name("ui_style.css")
_TONES = {"Looks lower risk": "low", "Suspicious": "mid", "High risk": "high"}
_KIND_ICON = {
    "url": "link", "upi": "card", "wifi": "wifi", "sms": "chat", "phone": "phone",
    "email": "mail", "crypto": "coin", "geo": "pin", "contact": "user",
    "calendar": "calendar", "text": "file", "risky_scheme": "alert",
}
_KIND_TITLE = {
    "upi": "UPI payment", "wifi": "Wi-Fi network", "sms": "Text message",
    "phone": "Phone call", "email": "Email", "crypto": "Crypto payment",
    "geo": "Location", "contact": "Contact card", "calendar": "Calendar event",
    "risky_scheme": "Unusual link scheme", "text": "Plain text", "url": "URL",
}

_PATHS = {
    "link": '<path d="M10 13a5 5 0 0 0 7.5.5l2-2a5 5 0 0 0-7-7l-1.1 1.1"/><path d="M14 11a5 5 0 0 0-7.5-.5l-2 2a5 5 0 0 0 7 7l1.1-1.1"/>',
    "card": '<rect x="2.5" y="5" width="19" height="14" rx="3"/><path d="M2.5 10h19"/>',
    "wifi": '<path d="M2.5 9a15 15 0 0 1 19 0"/><path d="M5.5 12.5a10.5 10.5 0 0 1 13 0"/><path d="M8.5 16a6 6 0 0 1 7 0"/><circle cx="12" cy="19" r="1"/>',
    "chat": '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12Z"/>',
    "phone": '<path d="M6.5 3h3l1.5 4-2 1.5a12 12 0 0 0 6.5 6.5l1.5-2 4 1.5v3a2 2 0 0 1-2.2 2A16 16 0 0 1 4.5 5.2 2 2 0 0 1 6.5 3Z"/>',
    "mail": '<rect x="2.5" y="5" width="19" height="14" rx="3"/><path d="m3.5 7 8.5 6 8.5-6"/>',
    "coin": '<circle cx="12" cy="12" r="9"/><path d="M9.5 8h4a2 2 0 0 1 0 4h-4m0 0h5a2 2 0 0 1 0 4h-5m2-10v12"/>',
    "pin": '<path d="M12 21s7-6.1 7-11a7 7 0 1 0-14 0c0 4.9 7 11 7 11Z"/><circle cx="12" cy="10" r="2.5"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    "alert": '<path d="M12 3 2.5 20h19L12 3Z"/><path d="M12 9v5"/><circle cx="12" cy="17" r=".6"/>',
    "file": '<path d="M6 3h9l4 4v14H6z"/><path d="M9 12h7M9 16h5"/>',
    "shield": '<path d="M12 3 4.5 6v5.5c0 4.4 3 7.9 7.5 9.5 4.5-1.6 7.5-5.1 7.5-9.5V6L12 3Z"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="m8.5 12.5 2.5 2.5 4.5-5"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><circle cx="12" cy="7.6" r=".6"/>',
}
_ICON_SHIELD = (
    '<svg viewBox="0 0 24 24" fill="none"><path d="M12 2.5 4.5 5.6v5.8c0 4.6 3.1 8.2 7.5 9.6 4.4-1.4 7.5-5 7.5-9.6V5.6L12 2.5Z" '
    'fill="url(#qsLogoGrad)"/><path d="m8.8 11.9 2.2 2.2 4.2-4.6" stroke="#04121c" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round"/><defs><linearGradient id="qsLogoGrad" x1="4" y1="3" x2="20" y2="21" gradientUnits="userSpaceOnUse">'
    '<stop stop-color="#00C3FF"/><stop offset="1" stop-color="#3CE6AC"/></linearGradient></defs></svg>'
)


def _e(value: object) -> str:
    return escape(str(value), quote=True)


def _icon(name: str, stroke: float = 1.7) -> str:
    return (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="'
        f'{stroke}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_PATHS.get(name, _PATHS["link"])}</svg>'
    )


def _tone_for_severity(flags: list[dict]) -> str:
    severities = {str(f.get("severity", "")).lower() for f in flags}
    if severities & {"high", "critical"}:
        return "high"
    if severities:
        return "mid"
    return "low"


def _sev_class(severity: str) -> str:
    s = severity.lower()
    if s in {"high", "critical"}:
        return "high"
    if s in {"medium", "mid", "warning"}:
        return "mid"
    return "low"


# --------------------------------------------------------------------------
# Style + static sections
# --------------------------------------------------------------------------
def inject() -> None:
    """Load the theme stylesheet once per rerun."""
    css = _CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def _qr_pattern(size: int = 11, accent: bool = True) -> str:
    finder = [
        [1, 1, 1, 1, 1],
        [1, 0, 0, 0, 1],
        [1, 0, 1, 0, 1],
        [1, 0, 0, 0, 1],
        [1, 1, 1, 1, 1],
    ]
    grid = [[0] * size for _ in range(size)]

    def put(r0: int, c0: int) -> None:
        for r in range(5):
            for c in range(5):
                grid[r0 + r][c0 + c] = finder[r][c]

    put(0, 0)
    put(0, size - 5)
    put(size - 5, 0)
    acc = 7
    cells = []
    for r in range(size):
        for c in range(size):
            in_finder = (r < 5 and c < 5) or (r < 5 and c >= size - 5) or (r >= size - 5 and c < 5)
            if in_finder:
                cls = "on" if grid[r][c] else ""
            else:
                acc = (acc * 31 + r * 17 + c * 13 + 5) % 97
                if accent and acc % 23 == 0:
                    cls = "acc"
                elif acc % 5 < 2:
                    cls = "on"
                else:
                    cls = ""
            cells.append(f'<span class="{cls}"></span>')
    return "".join(cells)


def _mini_row(label: str, value: str, width: int, delay: float) -> str:
    return (
        '<div class="qs-mini-row">'
        f"<span>{label} <b>{value}</b></span>"
        f'<div class="qs-mini-track"><i style="--w:{width}%;animation-delay:{delay}s"></i></div>'
        "</div>"
    )


def hero() -> str:
    return "".join([
        '<div class="qs-root">',
        '<header class="qs-top">',
        f'<div class="qs-brand"><span class="qs-logo">{_ICON_SHIELD}</span> QRShield <span class="qs-ver">Preview</span></div>',
        '<span class="qs-verified"><i></i> Runs locally · nothing leaves this device</span>',
        "</header>",
        '<section class="qs-hero">',
        '<div class="qs-hero-copy">',
        '<span class="qs-eyebrow">QR safety scanner</span>',
        '<h1 class="qs-h1">Know what a QR code hides <span class="qs-grad">before you open it.</span></h1>',
        '<p class="qs-sub">Drop in a QR image. QRShield decodes it locally, scores the risk, and shows exactly which signals moved the model.</p>',
        '<div class="qs-stats">'
        '<div class="qs-stat"><b>67</b><span>URL signals</span></div>'
        '<div class="qs-stat"><b>12</b><span>payload types</span></div>'
        '<div class="qs-stat"><b>0</b><span>network calls</span></div>'
        "</div>",
        "</div>",
        '<div class="qs-stage" aria-hidden="true">',
        '<div class="qs-glow-a"></div><div class="qs-glow-b"></div>',
        '<div class="qs-window">',
        '<div class="qs-win-bar"><div class="qs-win-dots"><span></span><span></span><span></span></div>'
        '<span class="qs-win-url">qrshield / scan</span>'
        '<span class="qs-win-live"><i></i>local</span></div>',
        '<div class="qs-win-body">',
        f'<div class="qs-mini"><div class="qs-mini-qr">{_qr_pattern()}</div><div class="qs-mini-laser"></div></div>',
        '<div class="qs-mini-panel">'
        '<span class="qs-mini-risk"><i></i>High risk</span>'
        '<div class="qs-mini-score"><b>92</b><span>/100 risk score</span></div>'
        '<div class="qs-mini-rows">'
        + _mini_row("Brand impersonation", "+0.96", 88, 0.2)
        + _mini_row("No HTTPS", "+0.54", 62, 0.32)
        + _mini_row("Credential wording", "+0.38", 46, 0.44)
        + "</div></div></div></div>",
        f'<div class="qs-float qs-float-a">{_icon("shield")}<span><strong>On-device</strong> scan</span></div>',
        f'<div class="qs-float qs-float-b">{_icon("alert")}<span><strong>3</strong> red flags</span></div>',
        "</div>",
        "</section>",
        "</div>",
    ])


def section(kicker: str, title: str, sub: str = "") -> str:
    num, sep, label = kicker.partition("·")
    if sep:
        kicker_html = f'<span class="qs-kicker"><em>{_e(num.strip())}</em> {_e(label.strip())}</span>'
    else:
        kicker_html = f'<span class="qs-kicker">{_e(kicker)}</span>'
    sub_html = f'<p class="qs-sub2">{_e(sub)}</p>' if sub else ""
    return f'<div class="qs-section">{kicker_html}<h2 class="qs-h2">{_e(title)}</h2>{sub_html}</div>'


def code_heading(index: int) -> str:
    return f'<div class="qs-code-heading">{_icon("shield", 1.6)} Code {index}</div>'


def note(tone: str, text: str) -> str:
    icon = _icon("alert", 1.8) if tone == "warn" else _icon("info", 1.8)
    cls = "qs-note-warn" if tone == "warn" else "qs-note-info"
    return f'<div class="qs-note {cls}">{icon}<span>{_e(text)}</span></div>'


# --------------------------------------------------------------------------
# Result components
# --------------------------------------------------------------------------
def _flags_html(flags: list[dict]) -> str:
    if not flags:
        return ""
    cards = []
    for i, flag in enumerate(flags):
        sev = _sev_class(str(flag.get("severity", "low")))
        cards.append(
            f'<div class="qs-flag sev-{sev}" style="animation-delay:{0.05 * i:.2f}s">'
            '<div class="qs-flag-head">'
            f'<span class="qs-sev">{_e(flag.get("severity", "low"))}</span><span class="qs-flag-dot"></span>'
            "</div>"
            f'<div class="qs-flag-title">{_e(flag.get("title", "Signal"))}</div>'
            f'<div class="qs-flag-detail">{_e(flag.get("detail", ""))}</div>'
            "</div>"
        )
    return (
        '<div class="qs-block">'
        f'<h3 class="qs-block-title">Red flags <em>{len(flags)} found</em></h3>'
        f'<div class="qs-flags">{"".join(cards)}</div>'
        "</div>"
    )


def _gauge(percent: int, tone: str) -> str:
    radius = 52.0
    circ = 2 * math.pi * radius
    pct = max(0.0, min(1.0, percent / 100.0))
    gap = circ * (1 - pct)
    grad_id = f"qsGrad{tone.title()}"
    stops = (
        '<stop offset="0%" stop-color="#F04459"/><stop offset="100%" stop-color="#FB7185"/>'
        if tone == "high"
        else '<stop offset="0%" stop-color="#F59E0B"/><stop offset="100%" stop-color="#FBBF24"/>'
        if tone == "mid"
        else '<stop offset="0%" stop-color="#0093D0"/><stop offset="100%" stop-color="#22C7A0"/>'
    )
    return (
        '<div class="qs-gauge">'
        '<svg viewBox="0 0 120 120" role="img" aria-label="Combined risk score">'
        f'<defs><linearGradient id="{grad_id}" x1="10%" y1="0%" x2="90%" y2="100%">{stops}</linearGradient></defs>'
        '<circle class="track" cx="60" cy="60" r="52"/>'
        f'<circle class="val" cx="60" cy="60" r="52" style="--circ:{circ:.2f};--gap:{gap:.2f};stroke:url(#{grad_id})"/>'
        "</svg>"
        '<div class="qs-gauge-center">'
        f'<span class="qs-gauge-num">{percent}<small>%</small></span>'
        '<span class="qs-gauge-cap">combined risk</span>'
        "</div></div>"
    )


def _reasons_html(reasons: list[dict]) -> str:
    if not reasons:
        return ""
    max_abs = max(abs(float(r.get("contribution", 0.0))) for r in reasons) or 1.0
    bars = []
    for r in reasons:
        contribution = float(r.get("contribution", 0.0))
        direction = "up" if contribution > 0 else "down"
        width = max(4.0, abs(contribution) / max_abs * 100.0)
        name = _e(str(r.get("feature", "")).replace("_", " ").title())
        sign = "+" if contribution > 0 else ""
        word = "raises the score" if contribution > 0 else "lowers the score"
        bars.append(
            '<div class="qs-reason">'
            '<div class="qs-reason-top">'
            f'<span class="qs-reason-name">{name}<span class="qs-reason-dir">· {word}</span></span>'
            f'<span class="qs-reason-val {direction}">{sign}{contribution:.2f}</span>'
            "</div>"
            f'<div class="qs-bar"><div class="qs-bar-fill {direction}" style="--w:{width:.1f}%"></div></div>'
            "</div>"
        )
    return (
        '<div class="qs-block">'
        '<h3 class="qs-block-title">What moved the model <em>LightGBM raw-score contributions</em></h3>'
        '<p class="qs-block-sub">Positive values push the URL toward risk. Negative values pull it back. '
        "They are attributions, not separate probabilities.</p>"
        f'<div class="qs-reasons">{"".join(bars)}</div>'
        "</div>"
    )


def verdict_card(payload: str, verdict: dict, strategy: str, attempts: int) -> str:
    label = str(verdict.get("label", "Looks lower risk"))
    tone = _TONES.get(label, "low")
    score = float(verdict.get("score", 0.0))
    percent = int(round(score * 100))
    model_pct = float(verdict.get("model_probability", 0.0))
    rule_pct = float(verdict.get("rule_probability", 0.0))
    flags = verdict.get("flags", [])
    return (
        f'<div class="qs-card qs-tone-{tone} qs-reveal">'
        '<div class="qs-verdict">'
        + _gauge(percent, tone)
        + '<div class="qs-verdict-body">'
        f'<span class="qs-chip qs-chip-{tone}"><i></i> {_e(label)}</span>'
        '<div class="qs-kpis">'
        f'<div class="qs-kpi"><b>{model_pct:.0%}</b><span>model estimate</span></div>'
        f'<div class="qs-kpi"><b>{rule_pct:.0%}</b><span>rule evidence</span></div>'
        f'<div class="qs-kpi"><b style="font-size:.9rem">{_e(strategy)}</b><span>QR decode · {int(attempts)} {("try" if attempts == 1 else "tries")}</span></div>'
        "</div>"
        '<div class="qs-payload"><span class="qs-payload-title">Decoded payload</span>'
        f"<code>{_e(payload)}</code></div>"
        "</div></div>"
        + _reasons_html(verdict.get("reasons", []))
        + _flags_html(flags)
        + "</div>"
    )


def payload_card(payload: str, result: dict, strategy: str, attempts: int) -> str:
    kind = str(result.get("kind", "text"))
    fields = result.get("fields", {}) or {}
    flags = result.get("flags", []) or []
    tone = _tone_for_severity(flags)
    score = rule_weight(flags) if flags else 0.0
    title = _KIND_TITLE.get(kind, kind.replace("_", " ").title())
    icon = _icon(_KIND_ICON.get(kind, "file"))
    field_cards = "".join(
        f'<div class="qs-field"><span class="qs-field-k">{_e(key)}</span>'
        f'<span class="qs-field-v">{_e(value)}</span></div>'
        for key, value in fields.items()
    )
    fields_html = f'<div class="qs-fields">{field_cards}</div>' if field_cards else ""
    if flags:
        fill = "up" if tone != "low" else "down"
        indicator = (
            '<div class="qs-rule-meter">'
            f'<div class="qs-rule-line"><span>Rule-based risk indicator</span><span>{score:.0%}</span></div>'
            f'<div class="qs-bar"><div class="qs-bar-fill {fill}" style="--w:{max(4.0, score * 100):.0f}%"></div></div>'
            "</div>"
        )
    else:
        indicator = (
            f'<div class="qs-ok">{_icon("check", 1.8)} No specific red flags were triggered. '
            "Review the content before acting.</div>"
        )
    return (
        f'<div class="qs-card qs-tone-{tone} qs-reveal">'
        '<div class="qs-type-head">'
        f'<div class="qs-type-icon">{icon}</div>'
        "<div>"
        f'<h3 class="qs-type-title">{_e(title)}</h3>'
        '<div class="qs-type-meta">'
        '<span class="qs-chip qs-chip-neutral"><i></i> Payload type</span>'
        f'<span class="qs-meta-pill">QR decode: {_e(strategy)} · {int(attempts)} {("try" if attempts == 1 else "tries")}</span>'
        "</div></div></div>"
        '<div class="qs-payload"><span class="qs-payload-title">Decoded payload</span>'
        f"<code>{_e(payload)}</code></div>"
        + fields_html
        + indicator
        + _flags_html(flags)
        + "</div>"
    )


def redirect_card(chain: dict) -> str:
    hops = chain.get("chain", []) if isinstance(chain, dict) else []
    items = []
    for i, hop in enumerate(hops):
        items.append(
            f'<div class="qs-hop" style="animation-delay:{0.05 * i:.2f}s">'
            f'<span class="qs-hop-idx">{i + 1}</span><code>{_e(hop)}</code></div>'
        )
    return (
        '<div class="qs-card qs-redirect qs-reveal">'
        f'<h3 class="qs-block-title" style="margin-bottom:12px">Redirect chain <em>{len(hops)} {"hop" if len(hops) == 1 else "hops"}</em></h3>'
        f'<div class="qs-chain">{"".join(items)}</div>'
        '<p class="qs-block-sub" style="margin:12px 0 0">Response bodies are not downloaded. '
        "Redirect checks can still contact the listed sites.</p>"
        "</div>"
    )


def history(items: list[dict]) -> str:
    cards = []
    for i, item in enumerate(items):
        kind = str(item.get("kind", "text")).replace("_", " ").title()
        payload = str(item.get("payload", ""))
        short = payload if len(payload) <= 140 else payload[:139] + "…"
        cards.append(
            f'<div class="qs-hitem" style="animation-delay:{0.04 * i:.2f}s">'
            f'<span class="qs-hkind"><i></i>{_e(kind)}</span>'
            f'<span class="qs-hpayload">{_e(short)}</span></div>'
        )
    return f'<div class="qs-history">{"".join(cards)}</div>'


def about() -> str:
    return (
        '<div class="qs-about">'
        "<p>URL scores combine a calibrated lexical model with transparent red-flag rules. "
        "The model was evaluated on the bundled research datasets; results may not transfer to new sources.</p>"
        "<p>Non-URL QR payloads are handled with rules, not the trained URL model. "
        "Risk labels are estimates, and a low score does not prove that a destination is safe.</p>"
        '<div class="qs-about-pills"><span>Local decoding</span><span>Explainable model features</span>'
        "<span>Rule-based flags</span><span>Opt-in redirects</span><span>No auto-open</span></div>"
        "</div>"
    )


def footer() -> str:
    return (
        '<div class="qs-footer">'
        "<span><b>QRShield</b> · Research prototype. Not a security guarantee.</span>"
        "<span>Checks run locally · nothing is uploaded to a server</span>"
        "</div>"
    )
