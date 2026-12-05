import re
from dataclasses import dataclass

from .models import Content

DESC_MIN, DESC_MAX = 140, 160
PLACEHOLDER = re.compile(r"\[INSERT[^\]]*\]|\bTBD\b|\bTODO\b", re.IGNORECASE)
HEADING = re.compile(r"^(#{1,6})[ \t]*(.*?)[ \t]*$", re.MULTILINE)


@dataclass
class Issue:
    code: str
    severity: str  # "critical" blocks publishing, "warning" does not
    message: str


def run_seo_qa(content: Content) -> list[Issue]:
    issues: list[Issue] = []

    if not content.title:
        issues.append(Issue("missing_title", "critical", "Title is required."))
    if not content.slug:
        issues.append(Issue("missing_slug", "critical", "Slug is required."))

    n = len(content.description)
    if not DESC_MIN <= n <= DESC_MAX:
        issues.append(Issue(
            "description_length", "critical",
            f"Meta description is {n} characters; it must be {DESC_MIN}-{DESC_MAX}.",
        ))

    headings = HEADING.findall(content.body)
    h1_count = sum(1 for level, _ in headings if len(level) == 1)
    if h1_count != 1:
        issues.append(Issue("h1_count", "critical", f"Expected exactly one H1, found {h1_count}."))
    if any(not text for _, text in headings):
        issues.append(Issue("empty_heading", "critical", "Found a heading with no text."))

    if PLACEHOLDER.search(content.title + "\n" + content.description + "\n" + content.body):
        issues.append(Issue("placeholder_text", "critical", "Placeholder text found (INSERT, TBD, TODO)."))

    return issues


def has_blocking_issues(issues: list[Issue]) -> bool:
    return any(i.severity == "critical" for i in issues)