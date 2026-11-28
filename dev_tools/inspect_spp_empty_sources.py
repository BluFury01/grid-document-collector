
from scrapers.spp import SPPScraper

SOURCES = [
    ("79866", "Detailed Project Proposals"),
    ("382988", "REAL Resource Adequacy Subgroup"),
    ("253995", "Order 2222 Task Force"),
    ("208281", "Generator Interconnection"),
    ("28645", "Planning Studies"),
    ("18268", "Interregional Coordination"),
]

scraper = SPPScraper()

print("\nSPP ZERO-RESULT SOURCE INSPECTION")
print("=" * 65)

for folder_id, folder_name in SOURCES:
    print(f"\n\nSOURCE: {folder_name} ({folder_id})")
    print("-" * 65)

    try:
        url = f"{scraper.__class__.__module__ and 'https://www.spp.org'}/spp-documents-filings/?id={folder_id}"
        soup = scraper.get_page(url)

        cards = soup.select("div.doc")

        direct_files = 0
        child_folders = 0

        print(f"Listing entries: {len(cards)}")

        for card in cards:
            link = card.find("a", href=True)

            if not link:
                continue

            href = link["href"]
            title = link.get_text(" ", strip=True)
            classes = card.get("class", [])

            if "doc-folder" in classes:
                child_folders += 1
                child_id = scraper.get_folder_id(href)
                print(f"  FOLDER: {title} (ID: {child_id})")

            elif "/Documents/" in href:
                direct_files += 1
                posting_date = scraper.parse_posting_date(card)
                print(
                    f"  FILE: {title} | "
                    f"Date: {posting_date or 'Unknown'}"
                )

        print(f"\nDirect files: {direct_files}")
        print(f"Child folders: {child_folders}")

    except Exception as error:
        print(f"ERROR inspecting folder: {error}")

print("\n\nINSPECTION COMPLETE")
