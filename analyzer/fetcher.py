from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urljoin, urlparse

import requests

from analyzer.security import normalize_url, validate_hostname


DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; AIGrowthAnalyst/1.0; "
        "+https://your-domain.com/bot)"
    ),
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9",
}


@dataclass
class FetchResult:
    requested_url: str
    final_url: str
    status_code: int
    html: str
    content_type: str
    response_time_ms: int
    redirect_count: int


class FetchError(RuntimeError):
    """Raised when a webpage cannot be safely fetched."""


def fetch_page(
    raw_url: str,
    timeout: int = 15,
    max_redirects: int = 5,
) -> FetchResult:
    """
    Fetch a webpage while manually validating every redirect.

    Redirect validation is necessary because a public URL could redirect
    to a private or internal network address.
    """

    requested_url = normalize_url(raw_url)
    current_url = requested_url
    redirect_count = 0

    session = requests.Session()
    session.headers.update(DEFAULT_HEADERS)

    while True:
        try:
            response = session.get(
                current_url,
                timeout=timeout,
                allow_redirects=False,
                stream=True,
            )
        except requests.Timeout as exc:
            raise FetchError("The website took too long to respond.") from exc
        except requests.RequestException as exc:
            raise FetchError(f"Unable to access the website: {exc}") from exc

        if response.is_redirect or response.is_permanent_redirect:
            if redirect_count >= max_redirects:
                raise FetchError("The website redirected too many times.")

            redirect_location = response.headers.get("Location")

            if not redirect_location:
                raise FetchError("The website returned an invalid redirect.")

            next_url = urljoin(current_url, redirect_location)
            parsed_next_url = urlparse(next_url)

            if not parsed_next_url.hostname:
                raise FetchError("The website redirected to an invalid address.")

            validate_hostname(parsed_next_url.hostname)

            current_url = normalize_url(next_url)
            redirect_count += 1
            response.close()
            continue

        content_type = response.headers.get("Content-Type", "").lower()

        if "text/html" not in content_type:
            response.close()
            raise FetchError(
                f"The URL did not return an HTML webpage. Content type: {content_type}"
            )

        try:
            html = response.content.decode(
                response.encoding or response.apparent_encoding or "utf-8",
                errors="replace",
            )
        finally:
            response.close()

        return FetchResult(
            requested_url=requested_url,
            final_url=current_url,
            status_code=response.status_code,
            html=html,
            content_type=content_type,
            response_time_ms=int(response.elapsed.total_seconds() * 1000),
            redirect_count=redirect_count,
        )