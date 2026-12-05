from dataclasses import dataclass, field


@dataclass
class Content:
    """The CMS-independent representation of one article."""
    title: str
    slug: str
    description: str
    body: str                      # Markdown body, without frontmatter
    status: str = "draft"
    category: str = ""
    canonical_url: str = ""
    extra: dict = field(default_factory=dict)