"""Transparent, human-readable URL red-flag rules (complements the ML model)."""
from __future__ import annotations

import re

from .features import SUSPICIOUS_TLDS, brand_impersonation
from .urlparse_lite import TRUE_SHORTENERS, SHORTENERS, parse

SEVERITY_WEIGHT = {"high": 0.55, "medium": 0.22, "low": 0.06}


def _f(code, sev, title, detail):
    return {"code": code, "severity": sev, "title": title, "detail": detail}


def url_flags(url: str) -> list[dict]:
    raw = url.strip()
    p = parse(raw if "://" in raw else "http://" + raw)
    flags: list[dict] = []
    full = raw.lower()

    if p.scheme == "http":
        flags.append(_f("no_https", "low", "Not encrypted (HTTP)",
                        "The link does not use HTTPS, so data you enter could be intercepted."))
    if p.is_ip:
        flags.append(_f("ip_host", "high", "Address is a raw IP",
                        "Legitimate services use domain names; raw IP addresses are typical of throwaway phishing hosts."))
    if p.userinfo:
        flags.append(_f("userinfo_trick", "high", "Hidden '@' redirection trick",
                        f"Everything before '@' ('{p.userinfo[:30]}') is ignored by the browser; "
                        f"the real destination is '{p.host}'."))
    if "xn--" in p.host:
        flags.append(_f("punycode", "high", "Look-alike (punycode) domain",
                        "The domain uses internationalised characters that can imitate a real brand."))
    if p.registrable in TRUE_SHORTENERS:
        flags.append(_f("shortener", "medium", "URL shortener hides the real destination",
                        f"'{p.registrable}' redirects elsewhere. Expand the link before trusting it."))
    elif p.registrable in SHORTENERS:
        flags.append(_f("link_hub", "low", "Link hub / redirect service",
                        f"'{p.registrable}' forwards to other content."))
    if p.tld in SUSPICIOUS_TLDS:
        flags.append(_f("suspicious_tld", "medium", f"Domain ends in '.{p.tld}'",
                        "This top-level domain is heavily used by low-cost abusive sites."))
    imp = brand_impersonation(raw)
    if imp:
        flags.append(_f("brand_impersonation", "high", "Possible brand impersonation",
                        f"Mentions '{', '.join(imp[:3])}' but the real domain is '{p.registrable}'."))
    n_sub = len([x for x in p.subdomain.split(".") if x])
    if n_sub >= 3:
        flags.append(_f("many_subdomains", "medium", f"{n_sub} nested subdomains",
                        "Long subdomain chains are used to bury the real domain."))
    if p.port and p.port not in ("80", "443"):
        flags.append(_f("odd_port", "medium", f"Non-standard port :{p.port}",
                        "Legitimate public sites rarely use unusual ports."))
    if len(raw) > 120:
        flags.append(_f("very_long", "low", f"Very long URL ({len(raw)} chars)",
                        "Long URLs often hide tracking tokens or obfuscated redirects."))
    if re.search(r"(https?:|%3a%2f%2f)", (p.path + "?" + p.query).lower()):
        flags.append(_f("embedded_url", "medium", "Another URL is embedded in the link",
                        "Open-redirect and credential-harvest links often carry a second URL."))
    if len(re.findall(r"%[0-9a-fA-F]{2}", raw)) >= 6:
        flags.append(_f("heavy_encoding", "low", "Heavy percent-encoding",
                        "Excessive encoding can be used to evade filters."))
    if re.search(r"\.(exe|apk|scr|msi|bat|jar|vbs|ps1)(\?|$)", full):
        flags.append(_f("exec_download", "high", "Direct download of an executable",
                        "Scanning should never silently download a program."))
    if re.search(r"(login|signin|verify|update|secure|account|password|webscr)", (p.host + p.path).lower()) \
            and p.registrable.split(".")[0] not in ("login", "accounts"):
        flags.append(_f("credential_words", "low", "Credential-style wording",
                        "Words like login/verify/update appear; check you are on the official site."))
    return flags


def rule_weight(flags: list[dict]) -> float:
    """Noisy-OR combination of rule evidence in [0, 0.9]."""
    keep = 1.0
    for f in flags:
        keep *= 1 - SEVERITY_WEIGHT[f["severity"]]
    return min(1 - keep, 0.9)
