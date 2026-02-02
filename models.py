"""Data models for Confluence page parsing."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Author:
    """Represents a Confluence user."""

    display_name: str
    email: str | None = None
    account_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        result = {"display_name": self.display_name}
        if self.email:
            result["email"] = self.email
        if self.account_id:
            result["account_id"] = self.account_id
        return result


@dataclass
class PageMetadata:
    """Metadata for a Confluence page."""

    page_id: str
    title: str
    space_key: str
    url: str
    author: Author | None = None
    created_at: str | None = None
    last_modified: str | None = None
    version: int | None = None
    labels: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "page_id": self.page_id,
            "title": self.title,
            "space_key": self.space_key,
            "url": self.url,
            "author": self.author.to_dict() if self.author else None,
            "created_at": self.created_at,
            "last_modified": self.last_modified,
            "version": self.version,
            "labels": self.labels,
        }


@dataclass
class ContentSection:
    """A section of parsed content."""

    type: str  # heading, paragraph, list, code_block, table, link, image
    text: str | None = None
    level: int | None = None  # For headings
    ordered: bool | None = None  # For lists
    items: list[str] | None = None  # For lists
    language: str | None = None  # For code blocks
    code: str | None = None  # For code blocks
    headers: list[str] | None = None  # For tables
    rows: list[list[str]] | None = None  # For tables
    url: str | None = None  # For links/images
    alt_text: str | None = None  # For images

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {"type": self.type}
        if self.text is not None:
            result["text"] = self.text
        if self.level is not None:
            result["level"] = self.level
        if self.ordered is not None:
            result["ordered"] = self.ordered
        if self.items is not None:
            result["items"] = self.items
        if self.language is not None:
            result["language"] = self.language
        if self.code is not None:
            result["code"] = self.code
        if self.headers is not None:
            result["headers"] = self.headers
        if self.rows is not None:
            result["rows"] = self.rows
        if self.url is not None:
            result["url"] = self.url
        if self.alt_text is not None:
            result["alt_text"] = self.alt_text
        return result


@dataclass
class Attachment:
    """A file attached to a Confluence page."""

    id: str
    filename: str
    media_type: str
    size_bytes: int
    download_url: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "filename": self.filename,
            "media_type": self.media_type,
            "size_bytes": self.size_bytes,
            "download_url": self.download_url,
        }


@dataclass
class ChildPage:
    """A child page reference."""

    page_id: str
    title: str
    url: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "page_id": self.page_id,
            "title": self.title,
            "url": self.url,
        }


@dataclass
class ParsedPage:
    """Complete parsed Confluence page."""

    metadata: PageMetadata
    content: list[ContentSection] = field(default_factory=list)
    attachments: list[Attachment] = field(default_factory=list)
    child_pages: list[ChildPage] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "metadata": self.metadata.to_dict(),
            "content": {"sections": [s.to_dict() for s in self.content]},
            "attachments": [a.to_dict() for a in self.attachments],
            "child_pages": [c.to_dict() for c in self.child_pages],
        }
