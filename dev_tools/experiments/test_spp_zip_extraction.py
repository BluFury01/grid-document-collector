
from pathlib import Path

from core.database import load_documents
from scrapers.spp import SPPScraper

PROJECT_ROOT = Path(__file__).resolve().parent

records_before = load_documents()
record_count_before = len(records_before)

zip_record = next(
    r for r in records_before
    if r["source_url"].endswith(".zip")
    and "#member=" not in r["source_url"]
)

zip_path = PROJECT_ROOT / zip_record["local_path"]

document = {
    "url": zip_record["source_url"],
    "filename": zip_record["file_name"],
    "container_path": zip_record["container_path"],
    "folder_id": zip_record["container_id"],
    "folder_name": "Tariff Studies",
    "title": zip_record["title"],
    "posting_date": zip_record["posting_date"],
}

print("Testing ZIP:", zip_path.name)
print("CSV records before:", record_count_before)

scraper = SPPScraper()
scraper.extract_zip(zip_path, document)

records_after = load_documents()

print("\nTEST RESULTS")
print("CSV records before:", record_count_before)
print("CSV records after:", len(records_after))
print("Record count unchanged:", len(records_after) == record_count_before)

member_records = [
    r for r in records_after
    if "#member=" in r["source_url"]
]

print("Registered ZIP members:", len(member_records))
