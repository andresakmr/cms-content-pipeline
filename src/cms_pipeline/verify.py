import re
from dataclasses import dataclass

from .seo_qa import PLACEHOLDER, Issue


class VerifyError(Exception):
    pass


@dataclass
class PageData:
    status: int
    title: str
    h1s: list[str]
    meta_description: str
    canonical: str
    text: str


def fetch_page(url: str, timeout_ms: int = 15000) -> PageData:
    """Open the page in a real browser and collect what a visitor would get."""
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import sync_playwright

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page()
                resp = page.goto(url, timeout=timeout_ms, wait_until="load")

                def attr(selector: str, name: str) -> str:
                    el = page.query_selector(selector)
                    return (el.get_attribute(name) or "") if el else ""

                main = page.query_selector("main") or page.query_selector("body")
                return PageData(
                    status=resp.status if resp else 0,
                    title=page.title(),
                    h1s=[h.inner_text().strip() for h in page.query_selector_all("h1")],
                    meta_description=attr('meta[name="description"]', "content"),
                    canonical=attr('link[rel="canonical"]', "href"),
                    text=main.inner_text() if main else "",
                )
            finally:
                browser.close()
    except PlaywrightError as exc:
        raise VerifyError(f"Could not open {url} ({type(exc).__name__}).") from None


def evaluate_page(data: PageData, expected_title: str = "") -> list[Issue]:
    issues: list[Issue] = []
    if data.status != 200:
        issues.append(Issue("page_status", "critical", f"Page returned HTTP {data.status}, expected 200."))
    if expected_title and expected_title.lower() not in data.title.lower():
        issues.append(Issue("title_mismatch", "critical", f"Browser title is '{data.title}'."))
    if len(data.h1s) != 1:
        issues.append(Issue("h1_count", "critical", f"Rendered page has {len(data.h1s)} H1 elements, expected 1."))
    elif expected_title and data.h1s[0] != expected_title:
        issues.append(Issue("h1_mismatch", "critical", f"Rendered H1 is '{data.h1s[0]}'."))
    if not data.canonical:
        issues.append(Issue("missing_canonical", "critical", "No canonical link found."))
    if not data.meta_description:
        issues.append(Issue("missing_meta_description", "warning",
                            "No meta description in the page head (WordPress needs an SEO plugin for this)."))
    if len(re.findall(r"\w+", data.text)) < 100:
        issues.append(Issue("content_missing", "critical", "Main content looks empty or too short."))
    if PLACEHOLDER.search(data.text):
        issues.append(Issue("visible_placeholder", "critical", "Placeholder text is visible on the page."))
    return issues