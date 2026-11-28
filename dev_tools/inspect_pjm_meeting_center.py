
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE = "https://www.pjm.com"

PAGES = {
    "Meeting Center": "/committees-and-groups/meeting-center",
    "TEAC": "/committees-and-groups/committees/teac",
    "MRC": "/committees-and-groups/committees/mrc",
}

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (compatible; DocumentCollector/1.0)"
})

for name, path in PAGES.items():
    url = urljoin(BASE, path)

    print("\n" + "=" * 65)
    print(name.upper())
    print("=" * 65)

    response = session.get(url, timeout=90)
    print(f"HTTP: {response.status_code}")
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "lxml")

    # Look for archive links
    print("\nARCHIVE LINKS")

    found_archive = False

    for link in soup.find_all("a", href=True):
        text = link.get_text(" ", strip=True)
        href = urljoin(url, link["href"])

        if "archive" in (text + href).lower():
            found_archive = True
            print(f"Text: {text}")
            print(f"URL:  {href}")

    if not found_archive:
        print("No explicit archive links found.")

    # Look for year selectors and document filters
    print("\nSELECT ELEMENTS")

    for select in soup.find_all("select"):
        print(f"\nName: {select.get('name')}")
        print(f"ID:   {select.get('id')}")

        for option in select.find_all("option"):
            print(
                f"  Value: {option.get('value')} "
                f"| Text: {option.get_text(strip=True)}"
            )

    # Look for forms and their actions
    print("\nFORMS")

    for form in soup.find_all("form"):
        print(f"Action: {form.get('action')}")
        print(f"Method: {form.get('method')}")

    # Look for relevant JavaScript references
    print("\nRELEVANT SCRIPT REFERENCES")

    for script in soup.find_all("script", src=True):
        src = script["src"]

        if any(word in src.lower() for word in [
            "meeting", "search", "committee", "calendar"
        ]):
            print(urljoin(url, src))

    # Search raw HTML for clues
    print("\nRAW HTML CLUES")

    for term in ["archive", "meeting materials", "document type", "2025"]:
        print(f"{term}: {response.text.lower().count(term)} occurrences")
