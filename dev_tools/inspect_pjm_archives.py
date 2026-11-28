
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

BASE_URL = "https://www.pjm.com"

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (compatible; DocumentCollector/1.0)"
})


def fetch(url):
    print(f"\nFetching: {url}")
    response = session.get(url, timeout=90)
    print(f"HTTP status: {response.status_code}")
    response.raise_for_status()
    time.sleep(2)
    return response


# 1. Inspect robots.txt
robots_url = urljoin(BASE_URL, "/robots.txt")
robots_response = fetch(robots_url)

print("\n========== ROBOTS.TXT ==========")
print(robots_response.text[:10000])

# 2. Parse sitemap references
sitemap_urls = []

for line in robots_response.text.splitlines():
    if line.lower().startswith("sitemap:"):
        sitemap_urls.append(line.split(":", 1)[1].strip())

print("\n========== SITEMAP REFERENCES ==========")

for sitemap_url in sitemap_urls:
    print(sitemap_url)

# 3. Inspect sitemap entries for committee/archive pages
for sitemap_url in sitemap_urls[:5]:
    try:
        response = fetch(sitemap_url)
        soup = BeautifulSoup(response.content, "xml")

        locations = [
            loc.get_text(strip=True)
            for loc in soup.find_all("loc")
        ]

        relevant = [
            url for url in locations
            if "committee" in url.lower()
            or "group" in url.lower()
        ]

        print(f"\nSitemap: {sitemap_url}")
        print(f"Total URLs: {len(locations)}")
        print(f"Relevant committee/group URLs: {len(relevant)}")

        for url in relevant[:30]:
            print(f"  {url}")

    except Exception as error:
        print(f"Could not inspect sitemap: {error}")

# 4. Inspect the two known committee pages for archive clues
pages = {
    "TEAC": "https://www.pjm.com/committees-and-groups/committees/teac",
    "MRC": "https://www.pjm.com/committees-and-groups/committees/mrc",
}

for name, url in pages.items():
    response = fetch(url)
    soup = BeautifulSoup(response.text, "lxml")

    print(f"\n========== {name} PAGE ==========")
    print(f"Page title: {soup.title.get_text(strip=True) if soup.title else 'Unknown'}")

    links_2025 = []
    archive_links = []

    for link in soup.find_all("a", href=True):
        href = urljoin(url, link["href"])
        text = link.get_text(" ", strip=True)

        if "2025" in href or "2025" in text:
            links_2025.append((text, href))

        if any(word in (text + href).lower()
               for word in ["archive", "past meeting", "previous meeting"]):
            archive_links.append((text, href))

    print(f"Links mentioning 2025: {len(links_2025)}")
    for text, href in links_2025[:30]:
        print(f"  {text[:80]} -> {href}")

    print(f"\nPotential archive links: {len(archive_links)}")
    for text, href in archive_links[:20]:
        print(f"  {text[:80]} -> {href}")
