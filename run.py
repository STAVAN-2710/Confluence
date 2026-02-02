"""Simple script to parse a Confluence page - just run it!"""

import json
from confluence_client import ConfluenceClient

# Configure your page here
PAGE_URL = "https://stavansanyal.atlassian.net/wiki/spaces/~7120204284f1b95b504224b4bb0b9a2513eb99/pages/327681/Test+Page"

# Or use page ID directly (faster)
# PAGE_ID = "327681"


def main():
    client = ConfluenceClient()

    # Fetch the page
    page = client.get_page_from_url(PAGE_URL)
    # Or use: page = client.get_page(PAGE_ID)

    # Print as pretty JSON
    print(json.dumps(page.to_dict(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
