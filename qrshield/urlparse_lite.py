"""Small, dependency-free URL normalisation and parsing helpers.

We avoid network-dependent libraries (e.g. tldextract downloads the public
suffix list at runtime) so the app works offline and on any host.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# Second-level suffixes that behave like a TLD (small curated list, good enough
# for registrable-domain heuristics; not a full public-suffix implementation).
TWO_LEVEL_SUFFIXES = {
    "co.uk", "org.uk", "ac.uk", "gov.uk", "co.in", "org.in", "net.in", "ac.in",
    "gov.in", "co.jp", "ne.jp", "or.jp", "com.au", "net.au", "org.au", "co.nz",
    "com.br", "net.br", "org.br", "com.mx", "com.ar", "com.co", "com.tr",
    "com.cn", "net.cn", "org.cn", "com.hk", "com.sg", "com.my", "com.ph",
    "co.id", "co.za", "co.kr", "or.kr", "com.pk", "com.bd", "com.np", "com.lk",
    "com.eg", "com.sa", "com.ua", "com.ru", "com.pl", "com.vn", "co.th", "co.il",
}

SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly",
    "rebrand.ly", "cutt.ly", "shorturl.at", "tiny.cc", "rb.gy", "t.ly",
    "lnkd.in", "s.id", "bl.ink", "qr.io", "qrco.de", "q.gs", "v.gd", "soo.gd",
    "clck.ru", "shorte.st", "adf.ly", "bc.vc", "trib.al", "fb.me", "wa.me",
    "amzn.to", "youtu.be", "lnk.bio", "linktr.ee", "go.qr.io", "qr.page",
    "scan.page", "me-qr.com", "qrco.de", "l.ead.me", "hyperurl.co",
}
# Of these, true shorteners (destination hidden). Social/profile link hubs are
# benign hosts, so they are only flagged as "opaque redirect" at low severity.
TRUE_SHORTENERS = SHORTENERS - {"wa.me", "youtu.be", "fb.me", "linktr.ee", "lnk.bio", "amzn.to"}

_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.\-]*://")
_IPV4_RE = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")
_HEXIP_RE = re.compile(r"^(0x[0-9a-fA-F]+|\d{8,10})$")


def strip_scheme(url: str) -> str:
    return _SCHEME_RE.sub("", url.strip())


def get_scheme(url: str) -> str:
    m = _SCHEME_RE.match(url.strip())
    return m.group(0)[:-3].lower() if m else ""


def normalize(url: str) -> str:
    """Scheme-less, www-less, trailing-slash-less form used by the ML model.

    Removing the scheme is deliberate: the public training corpora are
    inconsistent about it (one stores bare domains), so keeping it would let
    the model learn dataset artefacts instead of phishing behaviour.
    """
    u = strip_scheme(url.strip())
    u = re.sub(r"^www\d*\.", "", u, flags=re.I)
    return u.rstrip("/")


@dataclass
class ParsedURL:
    raw: str
    scheme: str
    userinfo: str
    host: str
    port: str
    path: str
    query: str
    fragment: str
    registrable: str   # e.g. paypal.com
    subdomain: str     # e.g. secure.login
    tld: str           # e.g. com / co.uk
    is_ip: bool


def parse(url: str) -> ParsedURL:
    raw = url.strip()
    scheme = get_scheme(raw)
    rest = strip_scheme(raw)
    # split authority from path/query/fragment
    m = re.search(r"[/?#]", rest)
    authority, tail = (rest[: m.start()], rest[m.start():]) if m else (rest, "")
    userinfo = ""
    if "@" in authority:
        userinfo, authority = authority.rsplit("@", 1)
    host, port = authority, ""
    if authority.startswith("["):  # ipv6
        end = authority.find("]")
        host = authority[: end + 1]
        port = authority[end + 2:] if authority[end + 1: end + 2] == ":" else ""
    elif ":" in authority:
        host, port = authority.rsplit(":", 1)
        if not port.isdigit():
            host, port = authority, ""
    host = host.lower().strip(".")
    path = query = fragment = ""
    if tail:
        t = tail
        if "#" in t:
            t, fragment = t.split("#", 1)
        if "?" in t:
            t, query = t.split("?", 1)
        path = t
    is_ip = bool(_IPV4_RE.match(host) or _HEXIP_RE.match(host) or host.startswith("["))
    registrable = host
    subdomain = ""
    tld = ""
    if not is_ip and "." in host:
        labels = host.split(".")
        last2 = ".".join(labels[-2:])
        if last2 in TWO_LEVEL_SUFFIXES and len(labels) >= 3:
            registrable = ".".join(labels[-3:])
            subdomain = ".".join(labels[:-3])
            tld = last2
        else:
            registrable = last2
            subdomain = ".".join(labels[:-2])
            tld = labels[-1]
    return ParsedURL(raw, scheme, userinfo, host, port, path, query, fragment,
                     registrable, subdomain, tld, is_ip)
