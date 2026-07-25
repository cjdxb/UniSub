"""SSRF protection: resolve DNS and block private/metadata addresses."""
import ipaddress
import socket
from urllib.parse import urlparse

from app.errors import ErrorCode


# Private / loopback / link-local / metadata ranges to block
_BLOCKED_NETWORKS = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("169.254.0.0/16"),      # link-local / AWS metadata
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
    # Cloud metadata
    ipaddress.ip_network("100.100.100.200/32"),   # Alibaba Cloud
    ipaddress.ip_network("192.0.0.192/32"),        # AWS legacy
]

_BLOCKED_HOSTS = {"localhost"}

# Clash/Mihomo fake-ip mode normally synthesizes addresses from this
# benchmarking range.  A hostname resolving here is safe to hand back to the
# local proxy/TUN, but accepting the same range as a literal URL host would
# unnecessarily expose any real service reachable on that range.
_FAKE_IP_NETWORK = ipaddress.ip_network("198.18.0.0/15")


class SSRFError(Exception):
    """Raised when a URL is blocked by SSRF guard."""
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _is_blocked_ip(addr: str) -> bool:
    try:
        ip = ipaddress.ip_address(addr)
    except ValueError:
        return False
    if ip.is_loopback or ip.is_link_local or ip.is_private:
        return True
    for net in _BLOCKED_NETWORKS:
        if ip in net:
            return True
    return False


def _is_fake_ip(addr: str) -> bool:
    try:
        ip = ipaddress.ip_address(addr)
    except ValueError:
        return False
    return ip.version == _FAKE_IP_NETWORK.version and ip in _FAKE_IP_NETWORK


def _is_ip_literal(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return False
    return True


def check_url(url: str) -> str:
    """
    Validate a URL against SSRF rules.

    Returns the URL unchanged if safe.
    Raises SSRFError if blocked.
    """
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise SSRFError(ErrorCode.INVALID_URL, f"Unsupported scheme: {parsed.scheme}")

    host = parsed.hostname
    if not host:
        raise SSRFError(ErrorCode.INVALID_URL, "Missing host in URL")

    if host.lower() in _BLOCKED_HOSTS:
        raise SSRFError(ErrorCode.BLOCKED_PRIVATE_HOST, f"Host blocked: {host}")

    host_is_ip_literal = _is_ip_literal(host)

    # Resolve DNS and check each returned address
    try:
        addrs = socket.getaddrinfo(host, None)
    except socket.gaierror as exc:
        raise SSRFError(ErrorCode.INVALID_URL, f"DNS resolution failed: {exc}") from exc

    for family, _type, _proto, _cname, sockaddr in addrs:
        ip_str = sockaddr[0]
        # Fake-IP DNS is only compatible for domain-name URLs.  Keep literal
        # 198.18.0.0/15 URLs blocked so the exception cannot be used as a
        # general SSRF bypass.
        if not host_is_ip_literal and _is_fake_ip(ip_str):
            continue
        if _is_blocked_ip(ip_str):
            raise SSRFError(
                ErrorCode.BLOCKED_PRIVATE_HOST,
                f"Host {host} resolves to blocked address {ip_str}",
            )

    return url
