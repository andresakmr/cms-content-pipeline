from abc import ABC, abstractmethod
from dataclasses import dataclass

from ..models import Content


class PublisherError(Exception):
    def __init__(self, message: str, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


@dataclass
class PublishResult:
    id: str
    edit_url: str
    url: str
    raw: dict


class Publisher(ABC):
    """Every CMS adapter implements this. The core never knows which CMS it is."""

    @abstractmethod
    def validate_connection(self) -> None: ...

    @abstractmethod
    def create_draft(self, content: Content) -> PublishResult: ...

    @abstractmethod
    def verify_content(self, post_id: str, content: Content) -> list[str]:
        """Return a list of problems; empty means verified."""