from cms_pipeline.models import Content
from cms_pipeline.seo_qa import DESC_MAX, DESC_MIN, has_blocking_issues, run_seo_qa

GOOD_TITLE = "The Cost of Waiting to Use AI for Your Contract Management"
GOOD_SLUG = "cost-of-waiting"
GOOD_DESC = (
    "AI technology is becoming more and more mainstream, but implementing a "
    "contract intelligence solution like Terzo can still feel like a huge risk."
)
GOOD_BODY = f"# {GOOD_TITLE}\n\n" + ("This is a real sentence about contracts. " * 60) + "\n"


def make_content(**overrides) -> Content:
    data = dict(
        title=GOOD_TITLE,
        slug=GOOD_SLUG,
        description=GOOD_DESC,
        category="Contract Management",
        body=GOOD_BODY,
    )
    data.update(overrides)
    return Content(**data)


def codes(content: Content) -> set[str]:
    return {i.code for i in run_seo_qa(content)}


def test_sample_description_is_in_range():
    # Guards the test data itself: if someone edits GOOD_DESC, this fails first.
    assert DESC_MIN <= len(GOOD_DESC) <= DESC_MAX


def test_valid_article_passes():
    assert not has_blocking_issues(run_seo_qa(make_content()))


def test_missing_title_fails():
    assert "missing_title" in codes(make_content(title=""))


def test_missing_slug_fails():
    assert "missing_slug" in codes(make_content(slug=""))


def test_short_description_fails():
    assert "description_length" in codes(make_content(description="Too short."))


def test_long_description_fails():
    assert "description_length" in codes(make_content(description="x" * (DESC_MAX + 1)))


def test_duplicate_h1_fails():
    body = f"# {GOOD_TITLE}\n\ntext\n\n# Another H1\n\ntext\n"
    assert "h1_count" in codes(make_content(body=body))


def test_missing_h1_fails():
    assert "h1_count" in codes(make_content(body="## Only an H2\n\ntext\n"))


def test_empty_heading_fails():
    body = f"# {GOOD_TITLE}\n\n## \n\ntext\n"
    assert "empty_heading" in codes(make_content(body=body))


def test_placeholder_fails():
    body = f"# {GOOD_TITLE}\n\n[INSERT INTRO HERE]\n"
    assert "placeholder_text" in codes(make_content(body=body))

def test_too_short_body_fails():
    assert "too_short" in codes(make_content(body=f"# {GOOD_TITLE}\n\nShort.\n"))


def test_forbidden_phrase_warns_but_does_not_block():
    body = GOOD_BODY + "\nThis is a game-changing approach.\n"
    content = make_content(body=body)
    assert "forbidden_phrase" in codes(content)
    assert not has_blocking_issues(run_seo_qa(content))


def test_invalid_link_fails():
    body = GOOD_BODY + "\nSee [this page](htp:/broken).\n"
    assert "invalid_link" in codes(make_content(body=body))


def test_valid_link_passes():
    body = GOOD_BODY + "\nSee [Terzo](https://terzo.ai).\n"
    assert "invalid_link" not in codes(make_content(body=body))

def test_repeated_sentence_openings_warn():
    body = f"# {GOOD_TITLE}\n\n" + "Our tool helps teams. " * 4 + "\n"
    assert "repeated_openings" in codes(make_content(body=body))


def test_repeated_transitions_warn():
    body = GOOD_BODY + "\nMoreover, a. Furthermore, b. Additionally, c.\n"
    assert "repeated_transitions" in codes(make_content(body=body))