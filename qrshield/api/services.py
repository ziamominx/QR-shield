"""Scan service: a thin wrapper that reuses the existing QRShield engine.

No scoring logic lives here. Scores, flags and explanations come straight from
qrshield.model, qrshield.payload, qrshield.qr_io and qrshield.redirect.
This module only adds: category (green/amber/red/gray), the Buddy message, and
a consistent response shape shared by web, mobile and the browser extension.
"""
from __future__ import annotations

from datetime import datetime, timezone

from ..model import analyze_url
from ..payload import analyze
from ..qr_io import decode_image
from ..redirect import UnsafeTarget, expand_redirects
from . import buddy, config
from .errors import AppError


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _validate(value: str, field: str = "input") -> str:
    text = (value or "").strip()
    if not text:
        raise AppError(422, "empty_input", f"The {field} is empty.")
    if len(text) > config.MAX_PAYLOAD_CHARS:
        raise AppError(422, "input_too_long", f"The {field} is too long (limit {config.MAX_PAYLOAD_CHARS} characters).")
    return text


def category_for_url_label(label: str) -> str:
    if label == "High risk":
        return "red"
    if label == "Suspicious":
        return "amber"
    return "green"


def category_for_flags(flags: list[dict]) -> str:
    severities = {f.get("severity") for f in flags}
    if "high" in severities:
        return "red"
    if "medium" in severities:
        return "amber"
    return "green"


def _finding_titles(flags: list[dict]) -> list[str]:
    titles: list[str] = []
    for f in flags:
        title = f.get("title", "")
        if f.get("severity") in ("high", "medium") and title and title not in titles:
            titles.append(title)
    return titles


def _report(*, scan_type: str, payload: str, payload_type: str, category: str, lang: str,
            flags: list[dict], score: float | None = None, url_analysis: dict | None = None,
            payload_analysis: dict | None = None) -> dict:
    state = buddy.STATE_FOR_CATEGORY[category]
    findings = _finding_titles(flags) if category in ("red", "amber") else []
    if category in ("red", "amber") and not findings and score is not None and url_analysis:
        thr = url_analysis["thresholds"]
        findings = [f"Model score {score:.2f} (suspicious threshold {thr['suspicious']}, high-risk threshold {thr['high_risk']})"]
    return {
        "scan_type": scan_type,
        "payload": payload,
        "payload_type": payload_type,
        "category": category,
        "label": buddy.CATEGORY_LABELS[category],
        "message": buddy.SUMMARIES[category],
        "score": score,
        "flags": flags,
        "url_analysis": url_analysis,
        "payload_analysis": payload_analysis,
        "buddy": {"state": state, "message": buddy.message(state, lang, findings=findings, scan_type=scan_type)},
        "created_at": _now(),
    }


def url_report(url: str, lang: str = "en", check_redirects: bool = False, scan_type: str = "url") -> dict:
    url = _validate(url, "link")
    try:
        verdict = analyze_url(url)
    except Exception as exc:  # engine failure must never look like a safe result
        raise AppError(422, "analysis_failed", "QRShield could not analyse this link.") from exc
    category = category_for_url_label(verdict["label"])
    report = _report(
        scan_type=scan_type, payload=url, payload_type="url", category=category, lang=lang,
        flags=verdict["flags"], score=verdict["score"], url_analysis=verdict,
    )
    report["redirects"] = None
    if check_redirects:
        try:
            target = url if url.lower().startswith(("http://", "https://")) else "http://" + url
            report["redirects"] = expand_redirects(target)
        except (UnsafeTarget, OSError, ValueError) as exc:
            report["redirects"] = {"error": str(exc)}
    return report


def url_batch_report(urls: list[str], lang: str = "en") -> list[dict]:
    """Compact URL reports for page scanning. One failed link never hides the others."""
    results: list[dict] = []
    for raw in urls:
        url = (raw or "").strip()
        try:
            report = url_report(url, lang, False, scan_type="url")
        except AppError as exc:
            results.append({
                "url": url, "category": "gray", "label": buddy.CATEGORY_LABELS["gray"],
                "message": exc.message, "score": None, "flags": [],
                "buddy": {"state": "error", "message": buddy.message("error", lang, scan_type="url")},
            })
            continue
        results.append({
            "url": report["payload"],
            "category": report["category"],
            "label": report["label"],
            "message": report["message"],
            "score": report["score"],
            "flags": [f for f in report["flags"] if f.get("severity") in ("high", "medium")][:5],
            "buddy": report["buddy"],
        })
    return results


def payload_report(payload: str, lang: str = "en", scan_type: str = "payload", check_redirects: bool = False) -> dict:
    payload = _validate(payload, "QR content")
    try:
        result = analyze(payload)
    except Exception as exc:
        raise AppError(422, "analysis_failed", "QRShield could not analyse this content.") from exc
    if result["kind"] == "url":
        report = url_report(payload, lang, check_redirects, scan_type=scan_type)
        report["payload_analysis"] = result
        return report
    flags = result["flags"]
    category = category_for_flags(flags)
    report = _report(
        scan_type=scan_type, payload=payload, payload_type=result["kind"], category=category, lang=lang,
        flags=flags, score=None, payload_analysis=result,
    )
    report["fields"] = result["fields"]
    report["redirects"] = None
    return report


def qr_report(data: bytes, lang: str = "en", check_redirects: bool = False) -> dict:
    try:
        decoded = decode_image(data)
    except Exception as exc:
        raise AppError(422, "invalid_image", "Could not read this image. Use a PNG, JPEG, WEBP or BMP picture.") from exc
    if not decoded.ok:
        raise AppError(
            422, "qr_not_decoded",
            "No QR code could be decoded. Try a sharper, brighter image with the whole code visible.",
            buddy={"state": "error", "message": buddy.message("error", lang, scan_type="qr")},
        )
    codes = [payload_report(p, lang, scan_type="qr", check_redirects=check_redirects) for p in decoded.payloads]
    order = {"green": 0, "gray": 1, "amber": 2, "red": 3}
    overall = max((c["category"] for c in codes), key=lambda c: order[c])
    state = buddy.STATE_FOR_CATEGORY[overall]
    findings: list[str] = []
    for c in codes:
        if c["category"] in ("red", "amber"):
            findings += [t for t in _finding_titles(c["flags"]) if t not in findings]
    return {
        "count": len(codes),
        "strategy": decoded.strategy,
        "attempts": decoded.attempts,
        "category": overall,
        "label": buddy.CATEGORY_LABELS[overall],
        "message": buddy.SUMMARIES[overall],
        "buddy": {"state": state, "message": buddy.message(state, lang, findings=findings, scan_type="qr")},
        "codes": codes,
        "created_at": _now(),
    }


def redirect_report(url: str) -> dict:
    url = _validate(url, "link")
    try:
        return expand_redirects(url)
    except UnsafeTarget as exc:
        raise AppError(400, "unsafe_target", str(exc)) from exc
    except (OSError, ValueError) as exc:
        raise AppError(502, "redirect_failed", f"Redirect check stopped: {exc}") from exc
