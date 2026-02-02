"""Parse Confluence storage format (XHTML) into structured content."""

from bs4 import BeautifulSoup, NavigableString, Tag

from models import ContentSection


class ConfluenceHTMLParser:
    """Parses Confluence storage format HTML into structured sections."""

    def __init__(self, html_content: str):
        self.soup = BeautifulSoup(html_content, "html.parser")

    def parse(self) -> list[ContentSection]:
        """Parse the HTML content into a list of ContentSection objects."""
        sections: list[ContentSection] = []

        for element in self.soup.children:
            if isinstance(element, NavigableString):
                text = str(element).strip()
                if text:
                    sections.append(ContentSection(type="paragraph", text=text))
            elif isinstance(element, Tag):
                section = self._parse_element(element)
                if section:
                    if isinstance(section, list):
                        sections.extend(section)
                    else:
                        sections.append(section)

        return sections

    def _parse_element(self, element: Tag) -> ContentSection | list[ContentSection] | None:
        """Parse a single HTML element into a ContentSection."""
        tag_name = element.name.lower()

        # Headings
        if tag_name in ("h1", "h2", "h3", "h4", "h5", "h6"):
            level = int(tag_name[1])
            return ContentSection(
                type="heading", level=level, text=element.get_text(strip=True)
            )

        # Paragraphs
        if tag_name == "p":
            text = element.get_text(strip=True)
            if text:
                return ContentSection(type="paragraph", text=text)
            return None

        # Lists
        if tag_name in ("ul", "ol"):
            items = [li.get_text(strip=True) for li in element.find_all("li", recursive=False)]
            if items:
                return ContentSection(
                    type="list", ordered=(tag_name == "ol"), items=items
                )
            return None

        # Tables
        if tag_name == "table":
            return self._parse_table(element)

        # Code blocks (Confluence macro)
        if tag_name == "ac:structured-macro":
            macro_name = element.get("ac:name", "")
            if macro_name == "code":
                return self._parse_code_macro(element)

        # Pre/code blocks (standard HTML)
        if tag_name == "pre":
            code_elem = element.find("code")
            code_text = code_elem.get_text() if code_elem else element.get_text()
            return ContentSection(type="code_block", code=code_text)

        if tag_name == "code":
            return ContentSection(type="code_block", code=element.get_text())

        # Links
        if tag_name == "a":
            href = element.get("href", "")
            text = element.get_text(strip=True)
            return ContentSection(type="link", text=text, url=str(href))

        # Images
        if tag_name == "img":
            src = element.get("src", "")
            alt = element.get("alt", "")
            return ContentSection(type="image", url=str(src), alt_text=str(alt))

        # Confluence image macro
        if tag_name == "ac:image":
            url_elem = element.find("ri:url")
            attachment_elem = element.find("ri:attachment")
            if url_elem:
                url = url_elem.get("ri:value", "")
                return ContentSection(type="image", url=str(url))
            elif attachment_elem:
                filename = attachment_elem.get("ri:filename", "")
                return ContentSection(type="image", text=f"Attachment: {filename}")
            return None

        # Divs and other containers - recurse into children
        if tag_name in ("div", "span", "body", "section", "article"):
            child_sections: list[ContentSection] = []
            for child in element.children:
                if isinstance(child, Tag):
                    result = self._parse_element(child)
                    if result:
                        if isinstance(result, list):
                            child_sections.extend(result)
                        else:
                            child_sections.append(result)
                elif isinstance(child, NavigableString):
                    text = str(child).strip()
                    if text:
                        child_sections.append(ContentSection(type="paragraph", text=text))
            return child_sections if child_sections else None

        # Blockquotes
        if tag_name == "blockquote":
            text = element.get_text(strip=True)
            if text:
                return ContentSection(type="blockquote", text=text)
            return None

        # Horizontal rules
        if tag_name == "hr":
            return ContentSection(type="divider", text="---")

        return None

    def _parse_table(self, table: Tag) -> ContentSection | None:
        """Parse an HTML table into a ContentSection."""
        headers: list[str] = []
        rows: list[list[str]] = []

        # Find header row
        thead = table.find("thead")
        if thead:
            header_row = thead.find("tr")
            if header_row:
                headers = [
                    th.get_text(strip=True)
                    for th in header_row.find_all(["th", "td"])
                ]

        # Find body rows
        tbody = table.find("tbody")
        if tbody:
            for tr in tbody.find_all("tr"):
                row = [td.get_text(strip=True) for td in tr.find_all(["td", "th"])]
                if row:
                    rows.append(row)
        else:
            # No explicit tbody, get all rows
            for tr in table.find_all("tr"):
                cells = tr.find_all(["td", "th"])
                if not headers and all(c.name == "th" for c in cells):
                    headers = [c.get_text(strip=True) for c in cells]
                else:
                    row = [c.get_text(strip=True) for c in cells]
                    if row:
                        rows.append(row)

        if headers or rows:
            return ContentSection(type="table", headers=headers, rows=rows)
        return None

    def _parse_code_macro(self, macro: Tag) -> ContentSection | None:
        """Parse a Confluence code macro."""
        language = None
        code = ""

        # Get language parameter
        for param in macro.find_all("ac:parameter"):
            if param.get("ac:name") == "language":
                language = param.get_text(strip=True)

        # Get code body
        body = macro.find("ac:plain-text-body")
        if body:
            code = body.get_text()

        if code:
            return ContentSection(type="code_block", language=language, code=code)
        return None


def parse_confluence_html(html_content: str) -> list[ContentSection]:
    """Convenience function to parse Confluence HTML."""
    parser = ConfluenceHTMLParser(html_content)
    return parser.parse()
