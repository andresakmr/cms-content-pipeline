import re
from collections import Counter
from dataclasses import dataclass

from .models import Content

DESC_MIN, DESC_MAX = 140, 160
MIN_WORDS = 300
PLACEHOLDER = re.compile(r"\[INSERT[^\]]*\]|\bTBD\b|\bTODO\b", re.IGNORECASE)
HEADING = re.compile(r"^(#{1,6})[ \t]*(.*?)[ \t]*$", re.MULTILINE)
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]*)\)")
FORBIDDEN_PHRASES = [
    "in today's world",
    "in today's fast-paced",
    "game-changing",
    "revolutionary",
    "cutting-edge",
    "seamless",
    "best in the world",
    "guaranteed results",
]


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

    # Minimum length
    words = len(re.findall(r"\w+", content.body))
    if words < MIN_WORDS:
        issues.append(Issue(
            "too_short", "critical",
            f"Body has {words} words; the minimum is {MIN_WORDS}.",
        ))

    # Forbidden phrases (warning only, does not block)
    text = f"{content.title}\n{content.description}\n{content.body}".lower()
    for phrase in FORBIDDEN_PHRASES:
        if phrase in text:
            issues.append(Issue("forbidden_phrase", "warning", f"Avoid the phrase: '{phrase}'."))

    # Link validation
    for url in LINK.findall(content.body):
        if not re.match(r"^(https?://[^\s/]+\.[^\s/]+|/|#|mailto:)", url):
            issues.append(Issue("invalid_link", "critical", f"Link is not a valid URL: '{url}'."))

    # NEW: repeated sentence openings (a common sign of generated text)
    plain = re.sub(r"^#+.*$", "", content.body, flags=re.MULTILINE)
    sentences = re.split(r"(?<=[.!?])\s+", plain)
    openings = Counter(
        " ".join(re.findall(r"\w+", s.lower())[:3]) for s in sentences if len(s.split()) >= 4
    )
    for opening, count in openings.items():
        if opening and count >= 3:
            issues.append(Issue("repeated_openings", "warning",
                                f"{count} sentences start with '{opening}'."))

    # NEW: repeated transition words
    transitions = len(re.findall(r"\b(moreover|furthermore|additionally|in conclusion|in summary)\b", text))
    if transitions >= 3:
        issues.append(Issue("repeated_transitions", "warning",
                            f"Transition words like 'moreover' or 'furthermore' appear {transitions} times."))

    return issues


def has_blocking_issues(issues: list[Issue]) -> bool:
    return any(i.severity == "critical" for i in issues)