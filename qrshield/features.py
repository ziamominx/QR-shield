"""Lexical URL feature extraction (no network access, safe to run on any URL)."""
from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np

from .urlparse_lite import SHORTENERS, normalize, parse

SUSPICIOUS_TLDS = {
    "xyz", "top", "tk", "ml", "ga", "cf", "gq", "click", "link", "work", "zip",
    "mov", "loan", "men", "win", "bid", "country", "stream", "download", "review",
    "party", "trade", "date", "racing", "accountant", "science", "cricket",
    "faith", "icu", "cyou", "buzz", "monster", "rest", "support", "shop", "site",
    "online", "live", "cam", "fit", "bond", "sbs", "cfd", "quest",
}
COMMON_TLDS = {"com", "org", "net", "edu", "gov", "co.uk", "ac.uk", "gov.uk",
               "in", "co.in", "de", "fr", "jp", "ca", "au", "com.au", "nl"}

KEYWORDS = [
    "login", "log-in", "signin", "sign-in", "verify", "verification", "secure",
    "security", "account", "update", "confirm", "banking", "bank", "password",
    "passwd", "credential", "webscr", "cmd", "wallet", "invoice", "payment",
    "billing", "suspend", "unlock", "recover", "support", "helpdesk", "alert",
    "limited", "validate", "authenticate", "paypal", "ebay", "apple", "icloud",
    "microsoft", "office365", "outlook", "google", "gmail", "amazon", "netflix",
    "facebook", "instagram", "whatsapp", "paytm", "phonepe", "upi", "sbi",
    "hdfc", "icici", "axis", "kyc", "refund", "reward", "prize", "gift", "bonus",
    "free", "claim", "winner", "lottery", "crypto", "binance", "metamask",
]
BRANDS = ["paypal", "ebay", "apple", "icloud", "microsoft", "office365", "outlook",
          "google", "gmail", "amazon", "netflix", "facebook", "instagram",
          "whatsapp", "paytm", "phonepe", "sbi", "hdfc", "icici", "axisbank",
          "dhl", "fedex", "usps", "chase", "wellsfargo", "bankofamerica",
          "citibank", "dropbox", "linkedin", "twitter", "steam", "binance",
          "coinbase", "metamask", "irs", "hmrc", "airtel", "jio"]
EXEC_EXT = {"exe", "apk", "zip", "rar", "scr", "msi", "bat", "jar", "dmg", "iso", "js", "vbs", "ps1"}

FEATURE_NAMES: list[str] = []


def _entropy(s: str) -> float:
    if not s:
        return 0.0
    c = Counter(s)
    n = len(s)
    return -sum(v / n * math.log2(v / n) for v in c.values())


def _max_run(s: str, pred) -> int:
    best = cur = 0
    for ch in s:
        if pred(ch):
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return best


def _max_repeat(s: str) -> int:
    best = cur = 1 if s else 0
    for a, b in zip(s, s[1:]):
        cur = cur + 1 if a == b else 1
        best = max(best, cur)
    return best


def brand_impersonation(url: str) -> list[str]:
    """Brands that appear in the URL but are NOT the registrable domain."""
    p = parse(url if "://" in url else "http://" + url)
    reg_label = p.registrable.split(".")[0] if p.registrable else ""
    hay = (p.subdomain + "/" + p.path + "?" + p.query).lower()
    hits = []
    for b in BRANDS:
        if b in hay and b not in reg_label and b not in p.registrable:
            hits.append(b)
    # brand glued into a hyphenated registrable domain (paypal-secure.com)
    for b in BRANDS:
        if b in reg_label and reg_label != b and "-" in reg_label and b not in hits:
            hits.append(b)
    return hits


def extract(url: str) -> dict[str, float]:
    n = normalize(url)
    p = parse(url if "://" in url else "http://" + url)
    low = n.lower()
    host, path, query = p.host, p.path, p.query
    reg_label = p.registrable.split(".")[0] if p.registrable else ""
    f: dict[str, float] = {}
    f["url_len"] = len(n)
    f["host_len"] = len(host)
    f["path_len"] = len(path)
    f["query_len"] = len(query)
    f["n_dots"] = n.count(".")
    f["n_hyphen_url"] = n.count("-")
    f["n_hyphen_host"] = host.count("-")
    f["n_underscore"] = n.count("_")
    f["n_slash"] = n.count("/")
    f["n_digits"] = sum(c.isdigit() for c in n)
    f["n_letters"] = sum(c.isalpha() for c in n)
    L = max(len(n), 1)
    f["digit_ratio"] = f["n_digits"] / L
    f["letter_ratio"] = f["n_letters"] / L
    f["upper_ratio"] = sum(c.isupper() for c in n) / L
    f["special_ratio"] = sum((not c.isalnum()) for c in n) / L
    f["n_at"] = n.count("@")
    f["n_qmark"] = n.count("?")
    f["n_eq"] = n.count("=")
    f["n_amp"] = n.count("&")
    f["n_percent"] = n.count("%")
    f["n_hash"] = n.count("#")
    f["n_tilde"] = n.count("~")
    f["n_params"] = len([x for x in query.split("&") if x]) if query else 0
    f["host_digits"] = sum(c.isdigit() for c in host)
    f["host_digit_ratio"] = f["host_digits"] / max(len(host), 1)
    f["subdomain_count"] = len([x for x in p.subdomain.split(".") if x]) if p.subdomain else 0
    f["host_is_ip"] = float(p.is_ip)
    f["has_port"] = float(bool(p.port))
    f["nonstd_port"] = float(bool(p.port) and p.port not in ("80", "443"))
    f["has_userinfo"] = float(bool(p.userinfo))
    f["tld_len"] = len(p.tld)
    f["tld_suspicious"] = float(p.tld in SUSPICIOUS_TLDS)
    f["tld_common"] = float(p.tld in COMMON_TLDS)
    f["is_shortener"] = float(p.registrable in SHORTENERS)
    f["is_punycode"] = float("xn--" in host)
    f["host_entropy"] = _entropy(host)
    f["url_entropy"] = _entropy(low)
    f["path_entropy"] = _entropy(path + query)
    toks = [t for t in re.split(r"[^a-zA-Z0-9]+", low) if t]
    f["n_tokens"] = len(toks)
    f["longest_token"] = max((len(t) for t in toks), default=0)
    f["avg_token"] = float(np.mean([len(t) for t in toks])) if toks else 0.0
    f["max_digit_run"] = _max_run(n, str.isdigit)
    f["max_consonant_run_host"] = _max_run(reg_label, lambda c: c.isalpha() and c not in "aeiou")
    f["max_repeat_char"] = _max_repeat(n)
    f["reg_label_len"] = len(reg_label)
    f["reg_label_hyphens"] = reg_label.count("-")
    f["reg_label_digits"] = sum(c.isdigit() for c in reg_label)
    segs = [s for s in path.split("/") if s]
    f["path_depth"] = len(segs)
    f["longest_path_seg"] = max((len(s) for s in segs), default=0)
    f["double_slash_path"] = float("//" in path)
    last = segs[-1] if segs else ""
    ext = last.rsplit(".", 1)[-1].lower() if "." in last else ""
    f["ext_php"] = float(ext in {"php", "php3", "php5"})
    f["ext_html"] = float(ext in {"html", "htm", "shtml"})
    f["ext_asp"] = float(ext in {"asp", "aspx", "jsp", "cgi"})
    f["ext_exec"] = float(ext in EXEC_EXT)
    f["embedded_url"] = float(bool(re.search(r"(https?:|www\.|\.com/|%3a%2f%2f)", (path + "?" + query).lower())))
    f["has_wp_dir"] = float(bool(re.search(r"wp-(content|includes|admin)|/administrator/|/components/|/modules/", low)))
    f["has_cgi_bin"] = float("cgi-bin" in low)
    kw_hits = [k for k in KEYWORDS if k in low]
    f["kw_total"] = sum(low.count(k) for k in KEYWORDS)
    f["kw_distinct"] = len(kw_hits)
    f["kw_in_host"] = sum(k in host for k in KEYWORDS)
    f["kw_in_path"] = sum(k in (path + query).lower() for k in KEYWORDS)
    imp = brand_impersonation(url)
    f["brand_impersonation"] = len(imp)
    f["brand_in_subdomain"] = float(any(b in p.subdomain.lower() for b in BRANDS))
    f["https_in_host_or_path"] = float("https" in (host + path).lower())
    f["hex_encoded"] = len(re.findall(r"%[0-9a-fA-F]{2}", n))
    f["long_numeric_id"] = float(bool(re.search(r"\d{9,}", n)))
    f["has_base64_like"] = float(bool(re.search(r"[A-Za-z0-9+/_-]{40,}={0,2}", path + query)))
    return f


def feature_names() -> list[str]:
    global FEATURE_NAMES
    if not FEATURE_NAMES:
        FEATURE_NAMES = list(extract("example.com/a?b=1").keys())
    return FEATURE_NAMES


def vectorize(urls) -> np.ndarray:
    names = feature_names()
    rows = []
    for u in urls:
        try:
            d = extract(str(u))
        except Exception:  # never let one malformed URL crash a batch
            d = {k: 0.0 for k in names}
        rows.append([d.get(k, 0.0) for k in names])
    return np.asarray(rows, dtype=np.float32)
