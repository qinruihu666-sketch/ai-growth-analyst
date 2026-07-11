from __future__ import annotations

import os

import requests


PAGESPEED_ENDPOINT = (
    "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
)


class PageSpeedError(RuntimeError):
    """Raised when PageSpeed Insights data cannot be retrieved."""


def analyze_pagespeed(
    url: str,
    strategy: str = "mobile",
) -> dict:
    api_key = os.getenv("GOOGLE_PAGESPEED_API_KEY", "").strip()

    params = [
        ("url", url),
        ("strategy", strategy),
        ("category", "performance"),
        ("category", "accessibility"),
        ("category", "best-practices"),
        ("category", "seo"),
    ]

    # Avoid sending the placeholder value as an API key.
    if api_key and api_key != "your_api_key_here":
        params.append(("key", api_key))

    try:
        response = requests.get(
            PAGESPEED_ENDPOINT,
            params=params,
            timeout=120,
        )
    except requests.Timeout as exc:
        raise PageSpeedError(
            "PageSpeed Insights timed out after 120 seconds."
        ) from exc
    except requests.RequestException as exc:
        raise PageSpeedError(
            f"Could not connect to PageSpeed Insights: {exc}"
        ) from exc

    if not response.ok:
        try:
            error_data = response.json()
            error_message = (
                error_data
                .get("error", {})
                .get("message", response.text)
            )
        except ValueError:
            error_message = response.text

        raise PageSpeedError(
            f"PageSpeed API returned HTTP "
            f"{response.status_code}: {error_message}"
        )

    try:
        data = response.json()
    except ValueError as exc:
        raise PageSpeedError(
            "PageSpeed Insights returned invalid JSON."
        ) from exc

    lighthouse = data.get("lighthouseResult")

    if not lighthouse:
        loading_error = data.get("loadingExperience", {})
        raise PageSpeedError(
            "PageSpeed Insights did not return a Lighthouse result. "
            f"Response details: {loading_error}"
        )

    categories = lighthouse.get("categories", {})
    audits = lighthouse.get("audits", {})

    def category_score(name: str) -> int | None:
        score = categories.get(name, {}).get("score")

        if score is None:
            return None

        return round(score * 100)

    def numeric_value(audit_name: str) -> float | None:
        return audits.get(audit_name, {}).get("numericValue")

    return {
        "strategy": strategy,
        "performance": category_score("performance"),
        "accessibility": category_score("accessibility"),
        "best_practices": category_score("best-practices"),
        "seo": category_score("seo"),
        "lcp_ms": numeric_value("largest-contentful-paint"),
        "cls": numeric_value("cumulative-layout-shift"),
        "tbt_ms": numeric_value("total-blocking-time"),
        "speed_index_ms": numeric_value("speed-index"),
    }