
from scrapers.spp import SPPScraper

SOURCES = [
    ("382988", "REAL Resource Adequacy Subgroup"),
    ("253995", "Order 2222 Task Force"),
    ("18268", "Interregional Coordination"),
]

scraper = SPPScraper()

for folder_id, folder_name in SOURCES:
    print("\n" + "=" * 65)
    print(f"SOURCE: {folder_name} ({folder_id})")
    print("=" * 65)

    visited = set()

    try:
        documents = scraper.inspect_folder(
            folder_id,
            folder_name,
            visited=visited
        )

        print(f"\nFolders visited: {len(visited)}")
        print(f"Eligible documents: {len(documents)}")

        for doc in documents:
            print(
                f"{doc['filename']} | "
                f"Folder: {doc['folder_id']} | "
                f"Date: {doc['posting_date']}"
            )

    except Exception as error:
        print(f"ERROR: {error}")

print("\nINSPECTION COMPLETE")
