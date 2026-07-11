from __future__ import annotations

import re
from collections import Counter
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from analyzer.fetcher import FetchResult


def clean_text(value: str | None) -> str:
    if not value:
        return ""

    return re.sub(r"\s+", " ", value).strip()


def get_meta_content(
    soup: BeautifulSoup,
    *,
    name: str | None = None,
    property_name: str | None = None,
) -> str:
    if name:
        tag = soup.find("meta", attrs={"name": re.compile(f"^{re.escape(name)}$", re.I)})
    elif property_name:
        tag = soup.find(
            "meta",
            attrs={"property": re.compile(f"^{re.escape(property_name)}$", re.I)},
        )
    else:
        return ""

    return clean_text(tag.get("content")) if tag else ""


def is_internal_link(link: str, base_url: str) -> bool:
    link_host = urlparse(link).hostname
    base_host = urlparse(base_url).hostname

    return bool(link_host and base_host and link_host.lower() == base_host.lower())


def analyze_page(fetch_result: FetchResult) -> dict:
    soup = BeautifulSoup(fetch_result.html, "lxml")

    title = clean_text(soup.title.string if soup.title else "")
    meta_description = get_meta_content(soup, name="description")
    robots_meta = get_meta_content(soup, name="robots")

    canonical_tag = soup.find("link", rel=lambda value: value and "canonical" in value)
    canonical_url = (
        urljoin(fetch_result.final_url, canonical_tag.get("href"))
        if canonical_tag and canonical_tag.get("href")
        else ""
    )

    headings = {
        heading_name: [
            clean_text(tag.get_text(" ", strip=True))
            for tag in soup.find_all(heading_name)
        ]
        for heading_name in ("h1", "h2", "h3")
    }

    images = soup.find_all("img")
    missing_alt_images = []
    empty_alt_images = []
    lazy_loaded_images = 0

    for image in images:
        source = image.get("src") or image.get("data-src") or ""

        if not image.has_attr("alt"):
            missing_alt_images.append(source)
        elif not clean_text(image.get("alt")):
            empty_alt_images.append(source)

        if image.get("loading", "").lower() == "lazy":
            lazy_loaded_images += 1

    internal_links = set()
    external_links = set()

    for anchor in soup.find_all("a", href=True):
        href = clean_text(anchor.get("href"))

        if (
            not href
            or href.startswith("#")
            or href.startswith("mailto:")
            or href.startswith("tel:")
            or href.startswith("javascript:")
        ):
            continue

        absolute_url = urljoin(fetch_result.final_url, href)
        parsed = urlparse(absolute_url)

        if parsed.scheme not in {"http", "https"}:
            continue

        normalized_link = parsed._replace(fragment="").geturl()

        if is_internal_link(normalized_link, fetch_result.final_url):
            internal_links.add(normalized_link)
        else:
            external_links.add(normalized_link)

    page_text = clean_text(soup.get_text(" ", strip=True))
    words = re.findall(r"\b[\w'-]+\b", page_text)
    word_count = len(words)

    og_title = get_meta_content(soup, property_name="og:title")
    og_description = get_meta_content(soup, property_name="og:description")
    og_image = get_meta_content(soup, property_name="og:image")

    return {
        "requested_url": fetch_result.requested_url,
        "final_url": fetch_result.final_url,
        "status_code": fetch_result.status_code,
        "response_time_ms": fetch_result.response_time_ms,
        "redirect_count": fetch_result.redirect_count,

        "title": title,
        "title_length": len(title),

        "meta_description": meta_description,
        "meta_description_length": len(meta_description),

        "canonical_url": canonical_url,
        "robots_meta": robots_meta,

        "h1_list": headings["h1"],
        "h1_count": len(headings["h1"]),
        "h2_list": headings["h2"],
        "h2_count": len(headings["h2"]),
        "h3_count": len(headings["h3"]),

        "image_count": len(images),
        "images_missing_alt": missing_alt_images,
        "images_missing_alt_count": len(missing_alt_images),
        "images_empty_alt": empty_alt_images,
        "images_empty_alt_count": len(empty_alt_images),
        "lazy_loaded_image_count": lazy_loaded_images,

        "internal_links": sorted(internal_links),
        "internal_link_count": len(internal_links),
        "external_links": sorted(external_links),
        "external_link_count": len(external_links),

        "word_count": word_count,

        "open_graph": {
            "title": og_title,
            "description": og_description,
            "image": og_image,
        },
    }