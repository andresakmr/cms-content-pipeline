import os
import re

import markdown
import requests
from dotenv import load_dotenv

from ..models import Content
from .base import Publisher, PublisherError, PublishResult

HTTP_ERRORS = {
    401: ("Authentication failed (401). Check WORDPRESS_USERNAME and WORDPRESS_APP_PASSWORD.", False),
    403: ("Permission denied (403). This user's role cannot do that.", False),
    404: ("Not found (404). Check WORDPRESS_BASE_URL and that pretty permalinks are on.", False),
    429: ("Rate limited (429). Wait a moment and retry.", True),
}


def to_html(body: str) -> str:
    # The theme already renders the title as the page H1, so drop the body's H1.
    body = re.sub(r"^\s*#[ \t]+.*\n", "", body, count=1)
    return markdown.markdown(body)


class WordPressPublisher(Publisher):
    def __init__(self, base_url: str, username: str, app_password: str):
        self.base_url = base_url.rstrip("/")
        self._auth = (username, app_password)

    @classmethod
    def from_env(cls) -> "WordPressPublisher":
        load_dotenv()
        names = ["WORDPRESS_BASE_URL", "WORDPRESS_USERNAME", "WORDPRESS_APP_PASSWORD"]
        missing = [n for n in names if not os.getenv(n)]
        if missing:
            raise PublisherError(f"Missing environment variables: {', '.join(missing)}")
        return cls(*(os.environ[n] for n in names))

    def _request(self, method: str, path: str, **kwargs):
        url = f"{self.base_url}/wp-json/wp/v2{path}"
        try:
            resp = requests.request(method, url, auth=self._auth, timeout=15, **kwargs)
        except requests.RequestException as exc:
            raise PublisherError(f"Could not reach WordPress ({type(exc).__name__}).") from None
        if resp.status_code in HTTP_ERRORS:
            message, retryable = HTTP_ERRORS[resp.status_code]
            raise PublisherError(message, retryable=retryable)
        if not resp.ok:
            raise PublisherError(f"WordPress returned HTTP {resp.status_code}.")
        return resp.json()

    def validate_connection(self) -> None:
        self._request("GET", "/users/me")

    def _category_id(self, name: str) -> int | None:
        if not name:
            return None
        for cat in self._request("GET", "/categories", params={"search": name, "per_page": 100}):
            if cat["name"].lower() == name.lower():
                return cat["id"]
        raise PublisherError(f"Category '{name}' does not exist in WordPress. Create it first.")

    def create_draft(self, content: Content) -> PublishResult:
        payload = {
            "title": content.title,
            "slug": content.slug,
            "content": to_html(content.body),
            "excerpt": content.description,
            "status": "draft",  # always a draft first, whatever the frontmatter says
        }
        category_id = self._category_id(content.category)
        if category_id:
            payload["categories"] = [category_id]
        data = self._request("POST", "/posts", json=payload)
        return PublishResult(
            id=str(data["id"]),
            edit_url=f"{self.base_url}/wp-admin/post.php?post={data['id']}&action=edit",
            url=data.get("link", ""),
            raw={k: data.get(k) for k in ("id", "status", "slug", "link")},
        )

    def verify_content(self, post_id: str, content: Content) -> list[str]:
        data = self._request("GET", f"/posts/{post_id}", params={"context": "edit"})
        problems = []
        if data["title"]["raw"] != content.title:
            problems.append("title differs from the source file")
        if data["slug"] != content.slug:
            problems.append(f"slug is '{data['slug']}', expected '{content.slug}'")
        if not data["content"]["raw"].strip():
            problems.append("content is empty")
        if data["status"] != "draft":
            problems.append(f"status is '{data['status']}', expected 'draft'")
        return problems