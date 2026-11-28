
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE = "https://www.pjm.com"

PAGES = {
    "TEAC": "/committees-and-groups/committees/teac",
    "MRC": "/committees-and-groups/committees/mrc",
}

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (compatible; DocumentCollector/1.0)"
})

for name, path in PAGES.items():
    print("\n" + "=" * 70)
    print(f"TESTING {name}")
    print("=" * 70)

    page_url = urljoin(BASE, path)
    response = session.get(page_url, timeout=60)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "lxml")

    container = soup.find(id="meeting-materials-container")
    year_select = soup.find(id="materials-year")
    doc_type_select = soup.find(id="materials-docType")

    if not container or not year_select or not doc_type_select:
        print("Could not find required page elements.")
        continue

    committee_id = container.get("data-committee-id")

    years = [
        option.get("value")
        for option in year_select.find_all("option")
    ]

    doc_types = [
        {
            "value": option.get("value"),
            "text": option.get_text(strip=True)
        }
        for option in doc_type_select.find_all("option")
    ]

    print(f"Committee ID: {committee_id}")
    print(f"Available years: {years}")
    print(f"Document types: {doc_types}")

    print("\nRequesting 2025 materials...")

    
    endpoint = urljoin(
        BASE,
        "/m/CommitteesAndGroups/RefreshMaterials"
    )

    # Test different ways of sending the document-type filter.
    tests = [
        ("Empty docTypes", {}),
        ("Empty docTypes string", {"docTypes": ""}),
        ("All document types", {
            "docTypes[]": [
                item["value"] for item in doc_types
            ]
        }),
    ]

    for year in ["2026", "2025"]:
        for test_name, extra_params in tests:
            payload = {
                "committeeId": committee_id,
                "searchTerm": "",
                "year": year,
                "isAnnualMeeting": "false",
                **extra_params
            }

            result = session.post(
                endpoint,
                data=payload,
                headers={"Referer": page_url},
                timeout=90
            )

            result.raise_for_status()

            fragment = BeautifulSoup(result.text, "lxml")
            links = fragment.find_all("a", href=True)

            print(
                f"\nYear: {year} | Test: {test_name}"
                f"\nHTTP: {result.status_code}"
                f" | Response: {len(result.text):,} characters"
                f" | Links: {len(links)}"
            )

            for link in links[:5]:
                print(
                    " ",
                    link.get_text(" ", strip=True)[:90],
                    "->",
                    link["href"]
                )

            if "no-materials-message" in result.text:
                print("  PJM returned: No meeting materials")
