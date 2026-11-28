
import os
import re
import time
import requests

from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

OUTPUT_DIR = "diagnostics_output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

PAGES = {
    "SPP": "https://www.spp.org/spp-documents-filings/?id=18367",
    "PJM_TEAC": "https://www.pjm.com/committees-and-groups/committees/teac",
    "PJM_MRC": "https://www.pjm.com/committees-and-groups/committees/mrc",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 Chrome/130.0 Safari/537.36"
}

FILE_EXTENSIONS = (
    ".pdf", ".doc", ".docx", ".xls", ".xlsx",
    ".zip", ".csv", ".ppt", ".pptx"
)

session = requests.Session()
session.headers.update(HEADERS)


def inspect_page(name, url):
    print("\n" + "=" * 65)
    print(f"INSPECTING: {name}")
    print("=" * 65)

    response = None

    for attempt in range(1, 3):
        try:
            print(f"Attempt {attempt}...")

            response = session.get(url, timeout=90)
            response.raise_for_status()
            break

        except requests.RequestException as error:
            print(f"Request failed: {error}")

            if attempt == 2:
                return

            time.sleep(5)

    html = response.text

    # Save original HTML
    filename = os.path.join(OUTPUT_DIR, f"{name}.html")

    with open(filename, "w", encoding="utf-8") as file:
        file.write(html)

    print(f"Saved HTML: {filename}")
    print(f"Response size: {len(html):,} bytes")

    soup = BeautifulSoup(html, "lxml")

    # Find downloadable document links
    documents = []

    for link in soup.find_all("a", href=True):
        href = link["href"]
        full_url = urljoin(url, href)
        path = urlparse(full_url).path.lower()

        if path.endswith(FILE_EXTENSIONS):
            documents.append({
                "title": link.get_text(" ", strip=True),
                "url": full_url
            })

    print(f"\nDownloadable links found: {len(documents)}")

    for document in documents[:15]:
        print(f"  {document['title'][:60]}")
        print(f"  {document['url']}")

    # Identify JavaScript files
    scripts = soup.find_all("script", src=True)

    print(f"\nJavaScript files found: {len(scripts)}")

    for script in scripts:
        src = urljoin(url, script["src"])

        if name == "SPP":
            print(f"  {src}")

    # Search HTML for relevant terms
    search_terms = [
        "Documents/",
        "document_id",
        "documentId",
        "ajax",
        "18367",
        "DPA-",
        "filings",
        "api/"
    ]

    print("\nRelevant HTML references:")

    for term in search_terms:
        count = html.lower().count(term.lower())
        print(f"  {term}: {count} occurrences")

        if count and name == "SPP":
            position = html.lower().find(term.lower())
            snippet = html[max(0, position - 150):position + 300]
            print(f"    Example: {snippet[:400]}")

    # Inspect forms and their actions
    if name == "SPP":
        print("\nForms found:")

        for form in soup.find_all("form"):
            print(f"  Action: {form.get('action')}")
            print(f"  Method: {form.get('method')}")

    return documents


if __name__ == "__main__":

    for name, url in PAGES.items():
        inspect_page(name, url)
        time.sleep(2)

    print("\n" + "=" * 65)
    print("INSPECTION COMPLETE")
    print(f"HTML files saved in: {OUTPUT_DIR}")
