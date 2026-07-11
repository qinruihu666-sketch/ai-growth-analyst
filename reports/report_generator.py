from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse


ALLOWED_SCHEMES = {"http", "https"}


class UnsafeURLError(ValueError):
    """Raised when a URL is invalid or unsafe to fetch."""


def normalize_url(raw_url: str) -> str:
    """Normalize and perform basic validation on a user-entered URL."""

    url = raw_url.strip()

    if not url:
        raise UnsafeURLError("Please enter a website URL.")

    if "://" not in url:
        url = f"https://{url}"

    parsed = urlparse(url)

    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise UnsafeURLError("Only HTTP and HTTPS URLs are supported.")

    if not parsed.hostname:
        raise UnsafeURLError("The URL does not contain a valid hostname.")

    if parsed.username or parsed.password:
        raise UnsafeURLError("URLs containing usernames or passwords are not allowed.")

    validate_hostname(parsed.hostname)

    return parsed.geturl()


def validate_hostname(hostname: str) -> None:
    """
    Reject local, private and reserved IP addresses.

    This helps prevent the application from accessing internal services.
    """

    blocked_hostnames = {
        "localhost",
        "localhost.localdomain",
        "metadata.google.internal",
    }

    normalized_hostname = hostname.lower().rstrip(".")

    if normalized_hostname in blocked_hostnames:
        raise UnsafeURLError("Local or internal network addresses are not allowed.")

    try:
        address_info = socket.getaddrinfo(
            normalized_hostname,
            None,
            proto=socket.IPPROTO_TCP,
        )
    except socket.gaierror as exc:
        raise UnsafeURLError("The website hostname could not be resolved.") from exc

    resolved_ips = {entry[4][0] for entry in address_info}

    for ip_text in resolved_ips:
        ip = ipaddress.ip_address(ip_text)

        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
        ):
            raise UnsafeURLError(
                "Local, private or reserved network addresses are not allowed."
            )