"""Confluence API client wrapper."""

import os
import re
from urllib.parse import urlparse

from atlassian import Confluence
from dotenv import load_dotenv

from html_parser import parse_confluence_html
from models import (
    Attachment,
    Author,
    ChildPage,
    ContentSection,
    PageMetadata,
    ParsedPage,
)


class ConfluenceClient:
    """Client for interacting with Confluence Cloud API."""

    def __init__(
        self,
        url: str | None = None,
        email: str | None = None,
        api_token: str | None = None,
    ):
        """Initialize Confluence client.

        Args:
            url: Confluence base URL (e.g., https://your-domain.atlassian.net)
            email: Atlassian account email
            api_token: API token from https://id.atlassian.com/manage-profile/security/api-tokens

        If not provided, credentials are loaded from environment variables:
            CONFLUENCE_URL, CONFLUENCE_EMAIL, CONFLUENCE_API_TOKEN
        """
        load_dotenv()

        self.url = url or os.getenv("CONFLUENCE_URL")
        email = email or os.getenv("CONFLUENCE_EMAIL")
        api_token = api_token or os.getenv("CONFLUENCE_API_TOKEN")

        if not all([self.url, email, api_token]):
            missing = []
            if not self.url:
                missing.append("CONFLUENCE_URL")
            if not email:
                missing.append("CONFLUENCE_EMAIL")
            if not api_token:
                missing.append("CONFLUENCE_API_TOKEN")
            raise ValueError(
                f"Missing required credentials: {', '.join(missing)}. "
                "Please set them as environment variables or in a .env file."
            )

        self.confluence = Confluence(
            url=self.url,
            username=email,
            password=api_token,
            cloud=True,
        )

    def parse_url(self, url: str) -> dict[str, str]:
        """Extract page_id and space_key from a Confluence page URL.

        Args:
            url: Full Confluence page URL

        Returns:
            Dict with 'page_id' and 'space_key' keys
        """
        parsed = urlparse(url)

        # Pattern for cloud URLs: /wiki/spaces/{space}/pages/{page_id}/{title}
        pattern = r"/wiki/spaces/([^/]+)/pages/(\d+)"
        match = re.search(pattern, parsed.path)

        if match:
            return {"space_key": match.group(1), "page_id": match.group(2)}

        # Try alternate pattern: /pages/viewpage.action?pageId={id}
        if "pageId=" in url:
            page_id_match = re.search(r"pageId=(\d+)", url)
            if page_id_match:
                return {"page_id": page_id_match.group(1), "space_key": ""}

        raise ValueError(f"Could not extract page ID from URL: {url}")

    def get_page(self, page_id: str) -> ParsedPage:
        """Fetch and parse a Confluence page.

        Args:
            page_id: The Confluence page ID

        Returns:
            ParsedPage with metadata, content, attachments, and child pages
        """
        # Fetch page with expanded fields
        page = self.confluence.get_page_by_id(
            page_id=page_id,
            expand="body.storage,version,history,metadata.labels,space",
        )

        # Build metadata
        metadata = self._extract_metadata(page)

        # Parse content
        body_storage = page.get("body", {}).get("storage", {}).get("value", "")
        content = parse_confluence_html(body_storage) if body_storage else []

        # Get attachments
        attachments = self._get_attachments(page_id)

        # Get child pages
        child_pages = self._get_child_pages(page_id)

        return ParsedPage(
            metadata=metadata,
            content=content,
            attachments=attachments,
            child_pages=child_pages,
        )

    def _extract_metadata(self, page: dict) -> PageMetadata:
        """Extract metadata from a page response."""
        page_id = page.get("id", "")
        title = page.get("title", "")

        # Space info
        space = page.get("space", {})
        space_key = space.get("key", "")

        # Build URL
        page_url = f"{self.url}/wiki/spaces/{space_key}/pages/{page_id}"

        # Author info
        author = None
        history = page.get("history", {})
        created_by = history.get("createdBy", {})
        if created_by:
            author = Author(
                display_name=created_by.get("displayName", "Unknown"),
                email=created_by.get("email"),
                account_id=created_by.get("accountId"),
            )

        # Timestamps
        created_at = history.get("createdDate")
        last_modified = page.get("version", {}).get("when")

        # Version
        version = page.get("version", {}).get("number")

        # Labels
        labels_data = page.get("metadata", {}).get("labels", {}).get("results", [])
        labels = [label.get("name", "") for label in labels_data if label.get("name")]

        return PageMetadata(
            page_id=page_id,
            title=title,
            space_key=space_key,
            url=page_url,
            author=author,
            created_at=created_at,
            last_modified=last_modified,
            version=version,
            labels=labels,
        )

    def _get_attachments(self, page_id: str) -> list[Attachment]:
        """Get attachments for a page."""
        try:
            response = self.confluence.get_attachments_from_content(
                page_id=page_id,
                start=0,
                limit=100,
            )
        except Exception:
            return []

        attachments = []
        results = response.get("results", []) if isinstance(response, dict) else []

        for att in results:
            download_url = att.get("_links", {}).get("download", "")
            if download_url and not download_url.startswith("http"):
                download_url = f"{self.url}/wiki{download_url}"

            attachments.append(
                Attachment(
                    id=att.get("id", ""),
                    filename=att.get("title", ""),
                    media_type=att.get("mediaType", "application/octet-stream"),
                    size_bytes=att.get("extensions", {}).get("fileSize", 0),
                    download_url=download_url,
                )
            )

        return attachments

    def _get_child_pages(self, page_id: str) -> list[ChildPage]:
        """Get child pages of a page."""
        try:
            children = self.confluence.get_page_child_by_type(
                page_id=page_id,
                type="page",
                start=0,
                limit=100,
            )
        except Exception:
            return []

        child_pages = []
        results = children.get("results", []) if isinstance(children, dict) else []

        for child in results:
            child_id = child.get("id", "")
            space_key = child.get("space", {}).get("key", "")
            child_url = f"{self.url}/wiki/spaces/{space_key}/pages/{child_id}"

            child_pages.append(
                ChildPage(
                    page_id=child_id,
                    title=child.get("title", ""),
                    url=child_url,
                )
            )

        return child_pages

    def get_page_from_url(self, url: str) -> ParsedPage:
        """Fetch and parse a Confluence page from its URL.

        Args:
            url: Full Confluence page URL

        Returns:
            ParsedPage with metadata, content, attachments, and child pages
        """
        parsed = self.parse_url(url)
        return self.get_page(parsed["page_id"])
