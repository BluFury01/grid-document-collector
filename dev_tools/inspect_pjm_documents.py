
import requests
import time
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime

BASE = "https://www.pjm.com"

COMMITTEES = {
    "TEAC": "/committees-and-groups/committees/teac",
    "MRC": "/committees-and-groups/committees/mrc",
}

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (compatible; DocumentCollector/1.0)"
})

last_request = 0

def get_page(url):
    global last_request

    elapsed = time.time() - last_request
    if elapsed < 2:
        time.sleep(2 - elapsed)

    response = session.get(url, timeout=90)
    last_request = time.time()
    response.raise_for_status()
    return response

def extract_meeting_date(url):
    parts = urlparse(url).path.strip("/").split("/")

    for part in parts:
        date_part = part[:8]

        if len(date_part) == 8 and date_part.isdigit():
            try:
                return datetime.strptime(
                    date_part, "%Y%m%d"
                ).date().isoformat()
            except ValueError:
                pass

    return ""

for committee, path in COMMITTEES.items():

    print("\n" + "=" * 70)
    print(f"{committee} - 2025 DOCUMENT INSPECTION")
    print("=" * 70)

    page_url = urljoin(BASE, path)
    page_response = get_page(page_url)
    soup = BeautifulSoup(page_response.text, "lxml")

    container = soup.find(id="meeting-materials-container")
    if not container:
        print("Meeting materials container not found.")
        continue

    committee_id = container.get("data-committee-id")

    endpoint = urljoin(
        BASE,
        "/m/CommitteesAndGroups/RefreshMaterials"
    )

    response = session.post(
        endpoint,
        data={
            "committeeId": committee_id,
            "searchTerm": "",
            "year": "2025",
            "isAnnualMeeting": "false",
        },
        headers={"Referer": page_url},
        timeout=90
    )
    response.raise_for_status()
    last_request = time.time()

    fragment = BeautifulSoup(response.text, "lxml")

    documents = {}

    for link in fragment.find_all("a", href=True):
        href = link["href"].strip()

        if not href.startswith(
            "/-/media/DotCom/committees-groups/"
        ):
            continue

        full_url = urljoin(BASE, href)

        if full_url not in documents:
            documents[full_url] = {
                "title": link.get_text(" ", strip=True),
                "date": extract_meeting_date(full_url),
                "extension": urlparse(full_url).path.rsplit(
                    ".", 1
                )[-1].lower() if "." in urlparse(full_url).path else "",
            }

    print(f"Unique document URLs: {len(documents)}")

    extensions = {}
    for document in documents.values():
        ext = document["extension"] or "(none)"
        extensions[ext] = extensions.get(ext, 0) + 1

    print("\nFile formats:")
    for ext, count in sorted(extensions.items()):
        print(f"  {ext}: {count}")

    print("\nFirst 15 unique documents:")

    for url, document in list(documents.items())[:15]:
        print(f"\nTitle: {document['title']}")
        print(f"Meeting date: {document['date']}")
        print(f"Extension: {document['extension']}")
        print(f"URL: {url}")
