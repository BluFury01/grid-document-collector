
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE = "https://www.pjm.com"

PAGES = {
    "TEAC": "/committees-and-groups/committees/teac",
    "MRC": "/committees-and-groups/committees/mrc",
    # Add the remaining committee URLs from the original brief here.
}

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (compatible; DocumentCollector/1.0)"
})

for name, path in PAGES.items():
    print("\n" + "=" * 70)
    print(name)
    print("=" * 70)

    response = session.get(urljoin(BASE, path), timeout=60)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "lxml")

    container = soup.find(id="meeting-materials-container")
    year_select = soup.find(id="materials-year")

    if not container or not year_select:
        print("Meeting materials structure not found.")
        continue

    print("Committee ID:", container.get("data-committee-id"))
    print("Container ID:", container.get("id"))

    years = [
        option.get("value")
        for option in year_select.find_all("option")
    ]

    print("Available years:", years)

    print("2025 available:", "2025" in years)
