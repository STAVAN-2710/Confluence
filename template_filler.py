"""Word template filler using python-docx-template (docxtpl)."""

import json
from pathlib import Path
from typing import Any

from docxtpl import DocxTemplate


class TemplateFillerError(Exception):
    """Base exception for template filling errors."""

    pass


class TemplateNotFoundError(TemplateFillerError):
    """Raised when template file is not found."""

    pass


class InvalidDataError(TemplateFillerError):
    """Raised when JSON data is invalid."""

    pass


class WordTemplateFiller:
    """Fills Word document templates with JSON data using Jinja2 syntax."""

    def __init__(self, template_path: str | Path):
        """Initialize with a Word template file.

        Args:
            template_path: Path to the .docx template file

        Raises:
            TemplateNotFoundError: If template file doesn't exist
            TemplateFillerError: If template is not a .docx file
        """
        self.template_path = Path(template_path)
        if not self.template_path.exists():
            raise TemplateNotFoundError(f"Template not found: {template_path}")
        if self.template_path.suffix.lower() != ".docx":
            raise TemplateFillerError(f"Template must be a .docx file: {template_path}")

        self._template: DocxTemplate | None = None

    def _load_template(self) -> DocxTemplate:
        """Load the template file (lazy loading)."""
        if self._template is None:
            self._template = DocxTemplate(str(self.template_path))
        return self._template

    def fill(
        self,
        data: dict[str, Any],
        output_path: str | Path,
    ) -> Path:
        """Fill template with data and save to output file.

        Args:
            data: Dictionary of context variables for template
            output_path: Path for the generated document

        Returns:
            Path to the generated document
        """
        doc = self._load_template()
        doc.render(data)

        output = Path(output_path)
        doc.save(str(output))
        return output

    def fill_from_json_file(
        self,
        json_path: str | Path,
        output_path: str | Path,
    ) -> Path:
        """Fill template with data from a JSON file.

        Args:
            json_path: Path to JSON data file
            output_path: Path for the generated document

        Returns:
            Path to the generated document

        Raises:
            InvalidDataError: If JSON file is invalid or not found
        """
        json_file = Path(json_path)
        if not json_file.exists():
            raise InvalidDataError(f"JSON file not found: {json_path}")

        try:
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise InvalidDataError(f"Invalid JSON: {e}")

        if not isinstance(data, dict):
            raise InvalidDataError("JSON root must be an object/dictionary")

        return self.fill(data, output_path)

    def fill_from_json_string(
        self,
        json_string: str,
        output_path: str | Path,
    ) -> Path:
        """Fill template with data from a JSON string.

        Args:
            json_string: JSON data as string
            output_path: Path for the generated document

        Returns:
            Path to the generated document

        Raises:
            InvalidDataError: If JSON is invalid
        """
        try:
            data = json.loads(json_string)
        except json.JSONDecodeError as e:
            raise InvalidDataError(f"Invalid JSON: {e}")

        if not isinstance(data, dict):
            raise InvalidDataError("JSON root must be an object/dictionary")

        return self.fill(data, output_path)


def fill_template(
    template_path: str | Path,
    data: dict[str, Any],
    output_path: str | Path,
) -> Path:
    """Convenience function to fill a template in one call.

    Args:
        template_path: Path to the .docx template file
        data: Dictionary of context variables
        output_path: Path for the generated document

    Returns:
        Path to the generated document
    """
    filler = WordTemplateFiller(template_path)
    return filler.fill(data, output_path)
