
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

FOLDERS = {
    "ATSS Backlog Clearing Process": 19118,
    "ATSS Documents": 19480,
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; DocumentResearch/1.0)"
}

for folder_name, folder_id in FOLDERS.items():

    url = f"https://www.spp.org/spp-documents-filings/?id={folder_id}"

    print("\n" + "=" * 70)
    print(f"{folder_name} (ID: {folder_id})")
    print("=" * 70)

    response = requests.get(url, headers=HEADERS, timeout=60)
    print(f"HTTP status: {response.status_code}")
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "lxml")
    entries = soup.select("div.doc")

    print(f"Entries found: {len(entries)}")

    for item in entries:
        link = item.find("a", href=True)

        if not link:
            continue

        title = link.get_text(" ", strip=True)
        href = urljoin(url, link["href"])

        classes = item.get("class", [])
        entry_type = next(
            (c.replace("doc-", "") for c in classes if c.startswith("doc-")),
            "unknown"
        )

        size_element = item.find("span")
        date_element = item.find("small")

        size = size_element.get_text(" ", strip=True) if size_element else ""
        date = date_element.get_text(" ", strip=True) if date_element else ""

        print(f"\nType:  {entry_type}")
        print(f"Title: {title}")
        print(f"Date:  {date}")
        print(f"Size:  {size}")
        print(f"URL:   {href}")
