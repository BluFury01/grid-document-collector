
from scrapers.spp import SPPScraper

FOLDERS = [
    ("18348", "Governance and Administration"),
    ("18356", "Governance and Administration"),
    ("252257", "Governance and Administration"),
    ("296344", "Governance and Administration"),
    ("296339", "Governance and Administration"),
    ("255316", "Governance and Administration"),
    ("255317", "Governance and Administration"),
    ("171745", "Governance and Administration"),
    ("283204", "Governance and Administration"),
]

scraper = SPPScraper()

print("\nSPP GOVERNANCE FOLDER INVESTIGATION")
print("=" * 55)

total_documents = 0

for folder_id, folder_name in FOLDERS:
    print(f"\nChecking folder {folder_id}...")

    visited = set()

    try:
        documents = scraper.inspect_folder(
            folder_id,
            folder_name,
            visited=visited,
        )

        count = len(documents)
        total_documents += count

        print(f"Folders visited: {len(visited)}")
        print(f"Eligible documents: {count}")

        for doc in documents:
            print(
                "  ",
                doc["filename"],
                "|",
                doc["posting_date"],
            )

    except Exception as error:
        print(f"ERROR: {error}")

print("\n" + "=" * 55)
print("INVESTIGATION COMPLETE")
print("Total eligible documents:", total_documents)
