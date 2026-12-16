"""Classify what a QR code contains and analyse non-URL payloads.

QR codes carry more than web links (UPI payments, Wi-Fi credentials, SMS ...),
and many quishing/fraud cases abuse those. URL payloads go to the ML model;
everything else is analysed here with transparent rules.
"""
from __future__ import annotations

import re
from urllib.parse import parse_qs, unquote, urlparse

KNOWN_UPI_HANDLES = {
    "okaxis", "okhdfcbank", "okicici", "oksbi", "ybl", "ibl", "axl", "paytm", "apl",
    "upi", "sbi", "hdfcbank", "icici", "axisbank", "pnb", "boi", "cnrb", "unionbank",
    "kotak", "yesbank", "idfcbank", "indus", "federal", "rbl", "airtel", "jio",
    "freecharge", "postbank", "aubank", "fbl", "dbs", "okbizaxis", "ikwik", "slice",
}


def _flag(code, severity, title, detail):
    return {"code": code, "severity": severity, "title": title, "detail": detail}


def classify(payload: str) -> str:
    p = payload.strip()
    low = p.lower()
    if low.startswith(("http://", "https://")):
        return "url"
    if low.startswith("upi://"):
        return "upi"
    if low.startswith("wifi:"):
        return "wifi"
    if low.startswith("mailto:") or low.startswith("matmsg:"):
        return "email"
    if low.startswith(("sms:", "smsto:", "mms:")):
        return "sms"
    if low.startswith("tel:"):
        return "phone"
    if low.startswith(("bitcoin:", "ethereum:", "litecoin:", "monero:", "solana:", "tron:")):
        return "crypto"
    if low.startswith("geo:"):
        return "geo"
    if low.startswith(("begin:vcard", "mecard:")):
        return "contact"
    if low.startswith("begin:vevent"):
        return "calendar"
    if low.startswith(("intent:", "market:", "ms-", "javascript:", "data:", "file:")):
        return "risky_scheme"
    if low.startswith(("ftp://", "ftps://", "sftp://")):
        return "url"
    # scheme-less domain-like text, e.g. "example.com/login"
    if re.match(r"^[a-z0-9][a-z0-9.\-]*\.[a-z]{2,}([/:?#].*)?$", low) and " " not in low:
        return "url"
    return "text"


def analyze_upi(payload: str) -> dict:
    q = parse_qs(urlparse(payload).query, keep_blank_values=True)
    g = lambda k: unquote(q.get(k, [""])[0])
    vpa, name, amount, note = g("pa"), g("pn"), g("am"), g("tn")
    flags = []
    handle = vpa.split("@")[-1].lower() if "@" in vpa else ""
    if not vpa or "@" not in vpa:
        flags.append(_flag("upi_no_vpa", "high", "Missing or malformed payee",
                           "A valid UPI QR must contain a payee address (VPA)."))
    elif handle not in KNOWN_UPI_HANDLES:
        flags.append(_flag("upi_unknown_handle", "medium", "Unrecognised UPI handle",
                           f"The handle '@{handle}' is not in our list of common UPI providers."))
    if amount:
        flags.append(_flag("upi_prefilled_amount", "medium", "Pre-filled payment amount",
                           f"This QR asks you to PAY {amount} {g('cu') or 'INR'}. "
                           "You never need to scan a QR or enter a UPI PIN to RECEIVE money."))
    if not name:
        flags.append(_flag("upi_no_name", "low", "No payee name",
                           "Legitimate merchant QR codes normally include a business name."))
    if re.search(r"(refund|cashback|reward|kyc|lottery|prize|claim)", (note + name).lower()):
        flags.append(_flag("upi_lure_words", "high", "Scam-style wording",
                           "Words like refund/cashback/reward/KYC in a payment QR are a common scam lure."))
    return {"fields": {"Payee VPA": vpa, "Payee name": name, "Amount": amount, "Note": note},
            "flags": flags}


def analyze_wifi(payload: str) -> dict:
    body = payload[5:]
    fields = {}
    for part in re.split(r"(?<!\\);", body):
        if ":" in part:
            k, v = part.split(":", 1)
            fields[k.strip().upper()] = v.replace("\\;", ";")
    sec = fields.get("T", "").upper()
    flags = []
    if sec in ("", "NOPASS"):
        flags.append(_flag("wifi_open", "medium", "Open Wi-Fi network",
                           "Joining an unencrypted network exposes your traffic. Prefer networks you trust."))
    elif sec == "WEP":
        flags.append(_flag("wifi_wep", "medium", "Weak (WEP) Wi-Fi security",
                           "WEP is broken and can be cracked in minutes."))
    if fields.get("H", "").lower() == "true":
        flags.append(_flag("wifi_hidden", "low", "Hidden network", "Hidden SSIDs are unusual for public QR codes."))
    return {"fields": {"Network (SSID)": fields.get("S", ""), "Security": sec or "none",
                       "Password": "(hidden)" if fields.get("P") else "(none)"}, "flags": flags}


def analyze_sms_phone_email(kind: str, payload: str) -> dict:
    flags = []
    body = unquote(payload)
    if kind == "sms":
        flags.append(_flag("sms_prefilled", "medium", "Sends a text message",
                           "Scanning will prepare an SMS; premium-rate or subscription scams use this."))
        if re.search(r"(\b\d{4,6}\b)", body) and len(body) < 160:
            flags.append(_flag("sms_short_code", "low", "Short code / numeric destination",
                               "Short codes can be premium-rate numbers."))
    if kind == "phone":
        flags.append(_flag("phone_dial", "low", "Starts a phone call",
                           "Check the number before calling, especially unknown international numbers."))
    if kind == "email":
        flags.append(_flag("email_compose", "low", "Composes an email", "Check the recipient before sending."))
    return {"fields": {"Content": body[:300]}, "flags": flags}


def analyze_crypto(payload: str) -> dict:
    flags = [_flag("crypto_irreversible", "high", "Cryptocurrency payment request",
                   "Crypto transfers are irreversible. Never pay a wallet address from an unknown QR code.")]
    return {"fields": {"Content": payload[:200]}, "flags": flags}


def analyze_risky_scheme(payload: str) -> dict:
    return {"fields": {"Content": payload[:200]},
            "flags": [_flag("risky_scheme", "high", "Unusual or dangerous URI scheme",
                            "This QR triggers an app/intent/script action rather than opening a normal web page.")]}


def analyze(payload: str) -> dict:
    kind = classify(payload)
    base = {"kind": kind, "fields": {}, "flags": []}
    if kind == "upi":
        base.update(analyze_upi(payload))
    elif kind == "wifi":
        base.update(analyze_wifi(payload))
    elif kind in ("sms", "phone", "email"):
        base.update(analyze_sms_phone_email(kind, payload))
    elif kind == "crypto":
        base.update(analyze_crypto(payload))
    elif kind == "risky_scheme":
        base.update(analyze_risky_scheme(payload))
    elif kind in ("geo", "contact", "calendar", "text"):
        base["fields"] = {"Content": payload[:300]}
    return base
