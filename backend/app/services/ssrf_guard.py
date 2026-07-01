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

    # Resolve DNS and check each returned address
    try:
        addrs = socket.getaddrinfo(host, None)
    except socket.gaierror as exc:
        raise SSRFError(ErrorCode.INVALID_URL, f"DNS resolution failed: {exc}") from exc

    for family, _type, _proto, _cname, sockaddr in addrs:
        ip_str = sockaddr[0]
        if _is_blocked_ip(ip_str):
            raise SSRFError(
                ErrorCode.BLOCKED_PRIVATE_HOST,
                f"Host {host} resolves to blocked address {ip_str}",
            )

    return url
