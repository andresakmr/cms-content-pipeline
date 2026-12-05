import os

import pytest

from cms_pipeline.seo_qa import has_blocking_issues
from cms_pipeline.verify import PageData, evaluate_page, fetch_page

TITLE = "The Cost of Waiting to Use AI for Your Contract Management"


def page(**overrides) -> PageData:
    data = dict(
        status=200,
        title=f"{TITLE} – CMS Pipeline Test",
        h1s=[TITLE],
        meta_description="A description.",
        canonical="http://localhost:8080/cost-of-waiting/",
        text="real words " * 100,
    )
    data.update(overrides)
    return PageData(**data)


def codes(data: PageData) -> set[str]:
    return {i.code for i in evaluate_page(data, TITLE)}


def test_good_page_passes():
    assert not has_blocking_issues(evaluate_page(page(), TITLE))


def test_404_fails():
    assert "page_status" in codes(page(status=404))


def test_two_h1s_fail():
    assert "h1_count" in codes(page(h1s=[TITLE, "Another"]))


def test_visible_placeholder_fails():
    assert "visible_placeholder" in codes(page(text="word " * 100 + "[INSERT INTRO]"))


def test_missing_meta_description_warns_but_does_not_block():
    data = page(meta_description="")
    assert "missing_meta_description" in codes(data)
    assert not has_blocking_issues(evaluate_page(data, TITLE))


@pytest.mark.browser
@pytest.mark.skipif(not os.getenv("VERIFY_URL"), reason="set VERIFY_URL to run")
def test_live_page_in_real_browser():
    data = fetch_page(os.environ["VERIFY_URL"])
    assert not has_blocking_issues(evaluate_page(data, TITLE))