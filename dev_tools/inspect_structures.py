
import re
from pathlib import Path
from collections import Counter
from datetime import datetime
from urllib.parse import urljoin, urlparse, parse_qs

from bs4 import BeautifulSoup

BASE = Path("diagnostics_output")

# -------------------------
# SPP STRUCTURE
# -------------------------

print("\n" + "=" * 65)
print("SPP DOCUMENT STRUCTURE")
print("=" * 65)

html = (BASE / "SPP.html").read_text(encoding="utf-8")
soup = BeautifulSoup(html, "lxml")

spp_docs = soup.select("div.doc")

print(f"Document containers found: {len(spp_docs)}")

spp_dates = Counter()
spp_subfolders = []

for doc in spp_docs:
    link = doc.find("a", href=True)
    if not link:
        continue

    title = link.get_text(" ", strip=True)
    url = urljoin("https://www.spp.org", link["href"])

    date_element = doc.find("small")
    posting_date = date_element.get_text(strip=True) if date_element else ""

    if posting_date:
        spp_dates[posting_date] += 1

    print(f"\nTitle: {title}")
    print(f"URL: {url}")
    print(f"Date: {posting_date}")

print("\nSPP posting-date summary:")
for date, count in spp_dates.most_common():
    print(f"  {date}: {count}")

# Look for links to other SPP document folders
for link in soup.find_all("a", href=True):
    href = link["href"]

    if "spp-documents-filings" in href and "id=" in href:
        folder_id = parse_qs(urlparse(href).query).get("id", [""])[0]
        if folder_id:
            spp_subfolders.append((
                folder_id,
                link.get_text(" ", strip=True)
            ))

print("\nSPP folder links:")
for folder_id, title in sorted(set(spp_subfolders)):
    print(f"  {folder_id}: {title}")

# -------------------------
# PJM STRUCTURE
# -------------------------

print("\n" + "=" * 65)
print("PJM MEETING DOCUMENT STRUCTURE")
print("=" * 65)

meeting_pattern = re.compile(
    r"/committees-groups/[^/]+/([^/]+)/(\d{4})/(\d{8})/([^/]+)$",
    re.IGNORECASE
)

for page_name in ["PJM_TEAC", "PJM_MRC"]:

    print(f"\n--- {page_name} ---")

    html = (BASE / f"{page_name}.html").read_text(
        encoding="utf-8"
    )
    soup = BeautifulSoup(html, "lxml")

    seen = {}
    meeting_dates = Counter()
    years = Counter()
    permanent = 0
    examples = []

    for link in soup.find_all("a", href=True):

        url = urljoin(
            f"https://www.pjm.com/committees-and-groups/",
            link["href"]
        )

        path = urlparse(url).path
        match = meeting_pattern.search(path)

        if match:
            code, year, date, filename = match.groups()

            seen[url] = {
                "code": code,
                "year": year,
                "date": date,
                "filename": filename,
                "title": link.get_text(" ", strip=True)
            }

            meeting_dates[date] += 1
            years[year] += 1

            if len(examples) < 8:
                examples.append(seen[url])

        elif "/postings/" in path:
            permanent += 1

    print(f"Unique meeting document URLs: {len(seen)}")
    print(f"Permanent posting links: {permanent}")

    print("\nDocuments by year:")
    for year, count in sorted(years.items()):
        print(f"  {year}: {count}")

    print("\nMeeting dates:")
    for date in sorted(meeting_dates):
        print(f"  {date}: {meeting_dates[date]} links")

    print("\nSample meeting documents:")
    for item in examples:
        print(f"  {item['date']} | {item['title']}")
        print(f"    {item['filename']}")

    qualifying = [
        item for item in seen.values()
        if item["year"] >= "2025"
    ]

    print(
        f"\nDocuments dated 2025 onwards: {len(qualifying)}"
    )

print("\n" + "=" * 65)
print("STRUCTURAL INSPECTION COMPLETE")
