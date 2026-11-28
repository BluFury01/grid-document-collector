
from core.database import load_documents
from scrapers.spp import SPPScraper

records = load_documents()

# Select the existing original ZIP record.
record = next(
    r for r in records
    if r["source_url"].endswith(".zip")
    and "#member=" not in r["source_url"]
)

document = {
    "url": record["source_url"],
    "filename": record["file_name"],
    "container_path": record["container_path"],
    "folder_id": record["container_id"],
    "folder_name": "Tariff Studies",
    "title": record["title"],
    "posting_date": record["posting_date"],
}

print("Testing existing document:")
print(document["filename"])
print("Existing hash:", record["content_sha256"])

scraper = SPPScraper()
scraper.download_document(document)

print("\nTEST COMPLETE")

updated_records = load_documents()

updated = [
    r for r in updated_records
    if r["source_url"] == record["source_url"]
]

print("Versions registered:", len(updated))

for version in updated:
    print(
        "File:", version["local_path"],
        "| Hash:", version["content_sha256"][:12],
        "| ETag:", version.get("etag") or "blank",
    )
