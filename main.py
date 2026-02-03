"""Confluence page parser and Word template filler CLI."""

import argparse
import json
import sys

from confluence_client import ConfluenceClient
from template_filler import TemplateFillerError, WordTemplateFiller


def handle_parse(args):
    """Handle the 'parse' subcommand."""
    if not args.url and not args.page_id:
        print("Error: Either URL or --page-id is required", file=sys.stderr)
        sys.exit(1)

    try:
        client = ConfluenceClient()

        if args.url:
            print(f"Fetching page from URL: {args.url}", file=sys.stderr)
            page = client.get_page_from_url(args.url)
        else:
            print(f"Fetching page ID: {args.page_id}", file=sys.stderr)
            page = client.get_page(args.page_id)

        # Convert to JSON
        indent = 2 if args.pretty else None
        json_output = json.dumps(page.to_dict(), indent=indent, ensure_ascii=False)

        # Output
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(json_output)
            print(f"Output written to: {args.output}", file=sys.stderr)
        else:
            print(json_output)

    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error fetching page: {e}", file=sys.stderr)
        sys.exit(1)


def handle_fill(args):
    """Handle the 'fill' subcommand."""
    try:
        filler = WordTemplateFiller(args.template)

        if args.json_stdin:
            json_data = sys.stdin.read()
            output = filler.fill_from_json_string(json_data, args.output)
        elif args.json:
            output = filler.fill_from_json_file(args.json, args.output)
        else:
            print("Error: Either --json or --json-stdin is required", file=sys.stderr)
            sys.exit(1)

        print(f"Generated document: {output}", file=sys.stderr)

    except TemplateFillerError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def handle_parse_fill(args):
    """Handle the combined 'parse-fill' subcommand."""
    if not args.url and not args.page_id:
        print("Error: Either --url or --page-id is required", file=sys.stderr)
        sys.exit(1)

    try:
        # Parse Confluence page
        client = ConfluenceClient()
        if args.url:
            print(f"Fetching page from URL: {args.url}", file=sys.stderr)
            page = client.get_page_from_url(args.url)
        else:
            print(f"Fetching page ID: {args.page_id}", file=sys.stderr)
            page = client.get_page(args.page_id)

        # Fill template with parsed data
        filler = WordTemplateFiller(args.template)
        output = filler.fill(page.to_dict(), args.output)

        print(f"Generated document: {output}", file=sys.stderr)

    except (ValueError, TemplateFillerError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Confluence page parser and Word template filler.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s parse https://your-domain.atlassian.net/wiki/spaces/SPACE/pages/123456/Page
  %(prog)s parse --page-id 123456 --output page.json --pretty
  %(prog)s fill template.docx --json data.json --output report.docx
  %(prog)s parse-fill template.docx --page-id 123456 --output report.docx

Environment Variables:
  CONFLUENCE_URL        Your Atlassian domain (e.g., https://your-domain.atlassian.net)
  CONFLUENCE_EMAIL      Your Atlassian account email
  CONFLUENCE_API_TOKEN  API token from https://id.atlassian.com/manage-profile/security/api-tokens
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # 'parse' subcommand
    parse_parser = subparsers.add_parser(
        "parse",
        help="Parse Confluence page to JSON",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parse_parser.add_argument("url", nargs="?", help="Confluence page URL")
    parse_parser.add_argument("--page-id", "-p", help="Page ID (alternative to URL)")
    parse_parser.add_argument(
        "--output", "-o", help="Output file path (default: stdout)"
    )
    parse_parser.add_argument(
        "--pretty", action="store_true", help="Pretty print JSON output"
    )

    # 'fill' subcommand
    fill_parser = subparsers.add_parser(
        "fill",
        help="Fill Word template with JSON data",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    fill_parser.add_argument("template", help="Path to Word template (.docx)")
    fill_parser.add_argument("--json", "-j", help="Path to JSON data file")
    fill_parser.add_argument(
        "--json-stdin", action="store_true", help="Read JSON from stdin"
    )
    fill_parser.add_argument(
        "--output", "-o", required=True, help="Output file path (.docx)"
    )

    # 'parse-fill' subcommand
    parse_fill_parser = subparsers.add_parser(
        "parse-fill",
        help="Parse Confluence page and fill Word template in one step",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parse_fill_parser.add_argument("template", help="Path to Word template (.docx)")
    parse_fill_parser.add_argument("--url", help="Confluence page URL")
    parse_fill_parser.add_argument("--page-id", "-p", help="Page ID (alternative to URL)")
    parse_fill_parser.add_argument(
        "--output", "-o", required=True, help="Output file path (.docx)"
    )

    args = parser.parse_args()

    if args.command == "parse":
        handle_parse(args)
    elif args.command == "fill":
        handle_fill(args)
    elif args.command == "parse-fill":
        handle_parse_fill(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
