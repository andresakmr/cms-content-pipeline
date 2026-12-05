from pathlib import Path

import frontmatter

from .models import Content

KNOWN_FIELDS = {"title", "slug", "description", "status", "category", "canonical_url"}


def load_content(path: str | Path) -> Content:
    # "utf-8-sig" reads normal UTF-8 and silently drops the invisible BOM
    # marker that some Windows editors add at the start of a file.
    text = Path(path).read_text(encoding="utf-8-sig")
    post = frontmatter.loads(text)
    meta = post.metadata
    return Content(
        title=str(meta.get("title", "")).strip(),
        slug=str(meta.get("slug", "")).strip(),
        description=str(meta.get("description", "")).strip(),
        status=str(meta.get("status", "draft")).strip(),
        category=str(meta.get("category", "")).strip(),
        canonical_url=str(meta.get("canonical_url", "")).strip(),
        body=post.content,
        extra={k: v for k, v in meta.items() if k not in KNOWN_FIELDS},
    )