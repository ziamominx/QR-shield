"""Optional, bounded redirect inspection. It never downloads response bodies."""
from __future__ import annotations

import http.client
import ipaddress
import socket
import ssl
from urllib.parse import urljoin, urlsplit


class UnsafeTarget(ValueError):
    pass


def _public_addresses(host: str, port: int) -> list[str]:
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise UnsafeTarget(f"Could not resolve {host}: {exc}") from exc
    addresses = sorted({info[4][0] for info in infos})
    if not addresses:
        raise UnsafeTarget("The host did not resolve to an IP address.")
    for address in addresses:
        ip = ipaddress.ip_address(address.split("%", 1)[0])
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        if not ip.is_global:
            raise UnsafeTarget(f"Blocked non-public destination address: {ip}")
    return addresses


def _request_once(url: str, timeout: float) -> tuple[int, str | None]:
    parsed = urlsplit(url)
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
        raise UnsafeTarget("Only ordinary HTTP/HTTPS links without embedded credentials are allowed.")
    port = parsed.port or (443 if scheme == "https" else 80)
    host = parsed.hostname.encode("idna").decode("ascii")
    addresses = _public_addresses(host, port)
    address = addresses[0]
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    conn = None
    try:
        if scheme == "https":
            conn = _PinnedHTTPSConnection(host, port, address, timeout, ssl.create_default_context())
        else:
            conn = _PinnedHTTPConnection(host, port, address, timeout)
        conn.request("GET", path, headers={"Host": parsed.netloc, "User-Agent": "QRShield-RedirectCheck/1.0",
                                           "Range": "bytes=0-0", "Connection": "close"})
        response = conn.getresponse()
        return response.status, response.getheader("Location")
    finally:
        if conn:
            conn.close()


class _PinnedHTTPConnection(http.client.HTTPConnection):
    def __init__(self, host, port, address, timeout):
        super().__init__(host, port, timeout=timeout)
        self.address = address

    def connect(self):
        self.sock = socket.create_connection((self.address, self.port), self.timeout)


class _PinnedHTTPSConnection(_PinnedHTTPConnection):
    def __init__(self, host, port, address, timeout, context):
        super().__init__(host, port, address, timeout)
        self.context = context

    def connect(self):
        raw = socket.create_connection((self.address, self.port), self.timeout)
        self.sock = self.context.wrap_socket(raw, server_hostname=self.host)


def expand_redirects(url: str, *, max_hops: int = 5, timeout: float = 4.0) -> dict:
    """Follow at most five public HTTP(S) redirects; disabled unless explicitly called."""
    if not 1 <= max_hops <= 5 or not 0.1 <= timeout <= 4.0:
        raise ValueError("max_hops must be 1..5 and timeout 0.1..4 seconds")
    current = url
    chain = [current]
    for _ in range(max_hops):
        status, location = _request_once(current, timeout)
        if status not in (301, 302, 303, 307, 308) or not location:
            return {"chain": chain, "final_url": current, "status": status, "hops": len(chain) - 1}
        target = urljoin(current, location)
        parsed = urlsplit(target)
        if parsed.scheme.lower() not in ("http", "https"):
            raise UnsafeTarget("Redirect attempted to leave HTTP/HTTPS.")
        current = target
        if current in chain:
            raise UnsafeTarget("Redirect loop detected.")
        chain.append(current)
    return {"chain": chain, "final_url": current, "status": None, "hops": len(chain) - 1,
            "note": "Hop limit reached; final URL was not fetched."}
