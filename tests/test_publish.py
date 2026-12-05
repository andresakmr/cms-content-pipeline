from pathlib import Path

from cms_pipeline import cli
from cms_pipeline.cli import main
from cms_pipeline.publishers.base import PublishResult

CONTENT = Path(__file__).resolve().parent.parent / "content"


class FakePublisher:
    def __init__(self):
        self.calls = []

    def validate_connection(self):
        self.calls.append("validate")

    def create_draft(self, content):
        self.calls.append("create")
        return PublishResult("1", "edit-url", "url", {})

    def verify_content(self, post_id, content):
        return []


def setup(monkeypatch):
    fake = FakePublisher()
    monkeypatch.setattr(cli, "get_publisher", lambda cms: fake)
    monkeypatch.setattr(cli, "log_event", lambda event: None)
    return fake


def test_dry_run_sends_nothing(monkeypatch):
    fake = setup(monkeypatch)
    assert main(["publish", str(CONTENT / "good-post.md"), "--dry-run"]) == 0
    assert fake.calls == []


def test_failed_qa_sends_nothing(monkeypatch):
    fake = setup(monkeypatch)
    assert main(["publish", str(CONTENT / "blocked-post.md"), "--publish"]) == 1
    assert fake.calls == []


def test_publish_creates_draft(monkeypatch):
    fake = setup(monkeypatch)
    assert main(["publish", str(CONTENT / "good-post.md"), "--publish"]) == 0
    assert fake.calls == ["validate", "create"]