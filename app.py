import streamlit as st
from dotenv import load_dotenv

from analyzer.fetcher import FetchError, fetch_page
from analyzer.page_analyzer import analyze_page
from analyzer.pagespeed import PageSpeedError, analyze_pagespeed
from analyzer.scoring import calculate_score
from analyzer.security import UnsafeURLError


load_dotenv()


st.set_page_config(
    page_title="AI Growth Analyst",
    page_icon="🚀",
    layout="wide",
)


def severity_icon(severity: str) -> str:
    """Return an icon for each issue severity level."""

    return {
        "critical": "🔴",
        "high": "🟠",
        "medium": "🟡",
        "low": "🔵",
    }.get(severity, "⚪")


st.title("🚀 AI Growth Analyst")
st.write("Analyze website SEO, structure, content and performance.")

website_url = st.text_input(
    "Website URL",
    placeholder="https://example.com",
)

analyze_button = st.button(
    "Analyze Website",
    type="primary",
    use_container_width=False,
)


if analyze_button:
    if not website_url.strip():
        st.warning("Please enter a website URL.")
        st.stop()

    pagespeed_result = None
    pagespeed_error = None

    try:
        with st.status(
            "Analyzing website...",
            expanded=True,
        ) as status:
            st.write("Validating URL...")
            fetch_result = fetch_page(website_url)

            st.write("Reading page structure...")
            page_result = analyze_page(fetch_result)

            st.write("Calculating website health score...")
            score_result = calculate_score(page_result)

            st.write("Running PageSpeed Insights...")

            try:
                pagespeed_result = analyze_pagespeed(
                    page_result["final_url"],
                    strategy="mobile",
                )
            except PageSpeedError as exc:
                pagespeed_error = str(exc)

            status.update(
                label="Analysis complete",
                state="complete",
                expanded=False,
            )

    except UnsafeURLError as exc:
        st.error(str(exc))
        st.stop()

    except FetchError as exc:
        st.error(str(exc))
        st.stop()

    except Exception as exc:
        st.error(
            "An unexpected error occurred while analyzing the website."
        )

        with st.expander("Technical error details"):
            st.code(str(exc))

        st.stop()

    # ---------------------------------------------------------
    # Website Health
    # ---------------------------------------------------------

    st.subheader("Website Health")

    score_col, issue_col, status_col, image_col = st.columns(4)

    score_col.metric(
        "On-Page SEO Score",
        f'{score_result["score"]}/100',
    )

    issue_col.metric(
        "Issues",
        score_result["issue_count"],
    )

    status_col.metric(
        "HTTP Status",
        page_result["status_code"],
    )

    image_col.metric(
        "Images",
        page_result["image_count"],
    )

    # ---------------------------------------------------------
    # PageSpeed Insights
    # ---------------------------------------------------------

    if pagespeed_result:
        st.divider()
        st.subheader("PageSpeed Insights — Mobile")

        performance_col, accessibility_col, best_col, seo_col = st.columns(4)

        performance_col.metric(
            "Performance",
            pagespeed_result["performance"]
            if pagespeed_result["performance"] is not None
            else "N/A",
        )

        accessibility_col.metric(
            "Accessibility",
            pagespeed_result["accessibility"]
            if pagespeed_result["accessibility"] is not None
            else "N/A",
        )

        best_col.metric(
            "Best Practices",
            pagespeed_result["best_practices"]
            if pagespeed_result["best_practices"] is not None
            else "N/A",
        )

        seo_col.metric(
            "Lighthouse SEO",
            pagespeed_result["seo"]
            if pagespeed_result["seo"] is not None
            else "N/A",
        )

        lcp_col, cls_col, tbt_col = st.columns(3)

        lcp = pagespeed_result["lcp_ms"]
        cls = pagespeed_result["cls"]
        tbt = pagespeed_result["tbt_ms"]

        lcp_col.metric(
            "Largest Contentful Paint",
            f"{round(lcp)} ms"
            if lcp is not None
            else "N/A",
        )

        cls_col.metric(
            "Cumulative Layout Shift",
            round(cls, 3)
            if cls is not None
            else "N/A",
        )

        tbt_col.metric(
            "Total Blocking Time",
            f"{round(tbt)} ms"
            if tbt is not None
            else "N/A",
        )

    else:
        st.warning(
            "PageSpeed Insights data could not be retrieved. "
            "The basic website analysis is still available."
        )

        if pagespeed_error:
            with st.expander("View PageSpeed error details"):
                st.code(pagespeed_error)

    # ---------------------------------------------------------
    # Basic Website Analysis
    # ---------------------------------------------------------

    st.divider()
    st.subheader("Basic Website Analysis")

    st.write(
        f'**Final URL:** {page_result["final_url"]}'
    )

    st.write(
        f'**Website Title:** '
        f'{page_result["title"] or "Not found"}'
    )

    st.write(
        f'**Title Length:** '
        f'{page_result["title_length"]}'
    )

    st.write(
        f'**Meta Description:** '
        f'{page_result["meta_description"] or "Not found"}'
    )

    st.write(
        f'**Meta Description Length:** '
        f'{page_result["meta_description_length"]}'
    )

    st.write(
        f'**Canonical URL:** '
        f'{page_result["canonical_url"] or "Not found"}'
    )

    st.write(
        f'**Robots Meta:** '
        f'{page_result["robots_meta"] or "Not found"}'
    )

    st.write(
        f'**H1 Count:** '
        f'{page_result["h1_count"]}'
    )

    st.write(
        f'**H2 Count:** '
        f'{page_result["h2_count"]}'
    )

    st.write(
        f'**H3 Count:** '
        f'{page_result["h3_count"]}'
    )

    st.write(
        f'**Word Count:** '
        f'{page_result["word_count"]}'
    )

    st.write(
        f'**Internal Links:** '
        f'{page_result["internal_link_count"]}'
    )

    st.write(
        f'**External Links:** '
        f'{page_result["external_link_count"]}'
    )

    st.write(
        f'**Response Time:** '
        f'{page_result["response_time_ms"]} ms'
    )

    st.write(
        f'**Redirect Count:** '
        f'{page_result["redirect_count"]}'
    )

    st.write(
        f'**Images:** '
        f'{page_result["image_count"]}'
    )

    st.write(
        f'**Images Missing Alt Attribute:** '
        f'{page_result["images_missing_alt_count"]}'
    )

    st.write(
        f'**Images With Empty Alt Text:** '
        f'{page_result["images_empty_alt_count"]}'
    )

    st.write(
        f'**Lazy-Loaded Images:** '
        f'{page_result["lazy_loaded_image_count"]}'
    )

    # ---------------------------------------------------------
    # Heading Details
    # ---------------------------------------------------------

    if page_result["h1_list"]:
        with st.expander("View H1 headings"):
            for heading in page_result["h1_list"]:
                st.write(f"- {heading}")

    if page_result["h2_list"]:
        with st.expander("View H2 headings"):
            for heading in page_result["h2_list"]:
                st.write(f"- {heading}")

    # ---------------------------------------------------------
    # Link Details
    # ---------------------------------------------------------

    if page_result["internal_links"]:
        with st.expander("View internal links"):
            for link in page_result["internal_links"]:
                st.write(link)

    if page_result["external_links"]:
        with st.expander("View external links"):
            for link in page_result["external_links"]:
                st.write(link)

    # ---------------------------------------------------------
    # Open Graph
    # ---------------------------------------------------------

    st.divider()
    st.subheader("Social Sharing Metadata")

    open_graph = page_result["open_graph"]

    st.write(
        f'**Open Graph Title:** '
        f'{open_graph["title"] or "Not found"}'
    )

    st.write(
        f'**Open Graph Description:** '
        f'{open_graph["description"] or "Not found"}'
    )

    st.write(
        f'**Open Graph Image:** '
        f'{open_graph["image"] or "Not found"}'
    )

    # ---------------------------------------------------------
    # Issues Found
    # ---------------------------------------------------------

    st.divider()
    st.subheader("Issues Found")

    if not score_result["issues"]:
        st.success(
            "No major issues were detected on this page."
        )

    else:
        for issue in score_result["issues"]:
            icon = severity_icon(issue["severity"])

            with st.expander(
                f'{icon} {issue["title"]} '
                f'— {issue["severity"].title()}'
            ):
                st.write(issue["description"])

                st.markdown("**Recommended action**")

                st.write(issue["recommendation"])