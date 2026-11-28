
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

URL = "https://www.spp.org/spp-documents-filings/?id=18372"

headers = {
    "User-Agent": "Mozilla/5.0 (compatible; DocumentResearch/1.0)"
}

print(f"Inspecting: {URL}")

response = requests.get(URL, headers=headers, timeout=60)
print(f"HTTP status: {response.status_code}")
response.raise_for_status()

soup = BeautifulSoup(response.text, "lxml")

print(f"HTML size: {len(response.content):,} bytes")

# Direct document entries
documents = soup.select("div.doc")

print("\n" + "=" * 65)
print("RAW HTML STRUCTURE")
print("=" * 65)

shown = 0

for item in documents:
    link = item.find("a", href=True)

    if not link:
        continue

    title = link.get_text(" ", strip=True)
    href = link["href"]

    if (
        "ATSS" in title
        or "/Documents/" in href
    ):
        print(f"\nENTRY: {title}")
        print(item.prettify()[:3000])
        shown += 1

    if shown >= 4:
        break

print(f"\nDocument containers found: {len(documents)}")

for item in documents:
    link = item.find("a", href=True)

    if not link:
        continue

    title = link.get_text(" ", strip=True)
    file_url = urljoin(URL, link["href"])

    date_element = item.select_one(".date, .document-date, span")
    date = date_element.get_text(" ", strip=True) if date_element else "Not identified"

    print(f"\nFILE: {title}")
    print(f"URL:  {file_url}")
    print(f"DATE: {date}")

# Potential subfolder links
print("\n" + "=" * 65)
print("POTENTIAL SUBFOLDERS")
print("=" * 65)

seen = set()

for link in soup.find_all("a", href=True):
    href = link["href"]
    title = link.get_text(" ", strip=True)

    if "spp-documents-filings" in href.lower() and "id=" in href.lower():
        folder_url = urljoin(URL, href)

        if folder_url not in seen:
            seen.add(folder_url)
            print(f"{title or '[No title]'}")
            print(f"  {folder_url}")

print(f"\nUnique folder links found: {len(seen)}")
