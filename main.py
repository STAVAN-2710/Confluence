"""Confluence page parser CLI."""

import argparse
import json
import sys

from confluence_client import ConfluenceClient


def main():
    parser = argparse.ArgumentParser(
        description="Parse Confluence pages and extract content as structured JSON.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s https://your-domain.atlassian.net/wiki/spaces/SPACE/pages/123456/Page+Title
  %(prog)s --page-id 123456
  %(prog)s --page-id 123456 --output page.json
  %(prog)s --page-id 123456 --pretty

Environment Variables:
  CONFLUENCE_URL        Your Atlassian domain (e.g., https://your-domain.atlassian.net)
  CONFLUENCE_EMAIL      Your Atlassian account email
  CONFLUENCE_API_TOKEN  API token from https://id.atlassian.com/manage-profile/security/api-tokens
        """,
    )

    parser.add_argument(
        "url",
        nargs="?",
        help="Confluence page URL",
    )
    parser.add_argument(
        "--page-id",
        "-p",
        help="Page ID (alternative to URL)",
    )
    parser.add_argument(
        "--output",
        "-o",
        help="Output file path (default: stdout)",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty print JSON output",
    )

    args = parser.parse_args()

    if not args.url and not args.page_id:
        parser.error("Either URL or --page-id is required")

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


if __name__ == "__main__":
    main()
