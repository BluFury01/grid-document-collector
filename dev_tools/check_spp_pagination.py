
from scrapers.spp import SPPScraper

scraper = SPPScraper()
soup = scraper.get_page(
    "https://www.spp.org/spp-documents-filings/?id=18447"
)

for card in soup.select("div.doc"):
    if not card.select_one('a[href*="/Documents/"]'):
        print(
            "Non-document entry:",
            card.get_text(" ", strip=True),
            "| Classes:",
            card.get("class"),
        )
