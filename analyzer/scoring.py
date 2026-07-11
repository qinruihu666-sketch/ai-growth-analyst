from __future__ import annotations


SEVERITY_PENALTIES = {
    "critical": 20,
    "high": 10,
    "medium": 5,
    "low": 2,
}


def add_issue(
    issues: list[dict],
    *,
    code: str,
    title: str,
    severity: str,
    description: str,
    recommendation: str,
) -> None:
    issues.append(
        {
            "code": code,
            "title": title,
            "severity": severity,
            "description": description,
            "recommendation": recommendation,
        }
    )


def calculate_score(result: dict) -> dict:
    issues: list[dict] = []

    if result["status_code"] >= 400:
        add_issue(
            issues,
            code="HTTP_ERROR",
            title=f'Page returned HTTP {result["status_code"]}',
            severity="critical",
            description="Search engines and visitors may not be able to access the page.",
            recommendation="Restore the page or redirect it to an appropriate working URL.",
        )

    if not result["title"]:
        add_issue(
            issues,
            code="MISSING_TITLE",
            title="Missing page title",
            severity="critical",
            description="The page does not contain a title tag.",
            recommendation="Add a unique and descriptive title tag.",
        )
    elif result["title_length"] < 30:
        add_issue(
            issues,
            code="SHORT_TITLE",
            title="Page title may be too short",
            severity="low",
            description=f'The title contains {result["title_length"]} characters.',
            recommendation="Make the title more descriptive without unnecessary keyword stuffing.",
        )
    elif result["title_length"] > 70:
        add_issue(
            issues,
            code="LONG_TITLE",
            title="Page title may be truncated",
            severity="medium",
            description=f'The title contains {result["title_length"]} characters.',
            recommendation="Consider shortening the title while preserving the primary topic.",
        )

    if not result["meta_description"]:
        add_issue(
            issues,
            code="MISSING_META_DESCRIPTION",
            title="Missing meta description",
            severity="high",
            description="The page does not provide a meta description.",
            recommendation="Write a unique description that summarizes the page and encourages clicks.",
        )
    elif result["meta_description_length"] < 70:
        add_issue(
            issues,
            code="SHORT_META_DESCRIPTION",
            title="Meta description may be too short",
            severity="low",
            description=(
                f'The description contains '
                f'{result["meta_description_length"]} characters.'
            ),
            recommendation="Add useful context about the page, service or product.",
        )
    elif result["meta_description_length"] > 170:
        add_issue(
            issues,
            code="LONG_META_DESCRIPTION",
            title="Meta description may be truncated",
            severity="medium",
            description=(
                f'The description contains '
                f'{result["meta_description_length"]} characters.'
            ),
            recommendation="Shorten the description and place important information first.",
        )

    if result["h1_count"] == 0:
        add_issue(
            issues,
            code="MISSING_H1",
            title="Missing primary heading",
            severity="high",
            description="No H1 heading was detected.",
            recommendation="Add one clear primary heading describing the page topic.",
        )
    elif result["h1_count"] > 1:
        add_issue(
            issues,
            code="MULTIPLE_H1",
            title="Multiple H1 headings detected",
            severity="low",
            description=f'{result["h1_count"]} H1 headings were found.',
            recommendation="Review whether one primary H1 would make the structure clearer.",
        )

    if not result["canonical_url"]:
        add_issue(
            issues,
            code="MISSING_CANONICAL",
            title="Missing canonical URL",
            severity="medium",
            description="No canonical link element was detected.",
            recommendation="Add a self-referencing canonical URL where appropriate.",
        )

    if "noindex" in result["robots_meta"].lower():
        add_issue(
            issues,
            code="NOINDEX",
            title="Page is marked noindex",
            severity="high",
            description="Search engines are being instructed not to index this page.",
            recommendation="Confirm whether noindex is intentional.",
        )

    if result["images_missing_alt_count"] > 0:
        add_issue(
            issues,
            code="MISSING_IMAGE_ALT",
            title="Images are missing alt attributes",
            severity="medium",
            description=(
                f'{result["images_missing_alt_count"]} images do not contain '
                f'an alt attribute.'
            ),
            recommendation="Add concise descriptive alt text to meaningful images.",
        )

    if result["word_count"] < 150:
        add_issue(
            issues,
            code="LOW_WORD_COUNT",
            title="Very little visible page content",
            severity="medium",
            description=f'Approximately {result["word_count"]} words were detected.',
            recommendation="Review whether the page adequately explains its topic and user value.",
        )

    if result["response_time_ms"] > 3000:
        add_issue(
            issues,
            code="SLOW_RESPONSE",
            title="Slow initial server response",
            severity="high",
            description=(
                f'The initial HTML request took approximately '
                f'{result["response_time_ms"]} ms.'
            ),
            recommendation="Review hosting, caching, backend processing and server configuration.",
        )

    score = 100

    for issue in issues:
        score -= SEVERITY_PENALTIES[issue["severity"]]

    score = max(0, min(100, score))

    severity_order = {
        "critical": 0,
        "high": 1,
        "medium": 2,
        "low": 3,
    }

    issues.sort(key=lambda issue: severity_order[issue["severity"]])

    return {
        "score": score,
        "issue_count": len(issues),
        "issues": issues,
    }