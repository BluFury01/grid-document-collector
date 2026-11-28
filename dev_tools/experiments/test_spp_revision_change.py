
import hashlib
import time
from pathlib import Path

import scrapers.spp as spp_module
from core.database import load_documents


PROJECT_ROOT = Path(__file__).resolve().parent

records = load_documents()

record = next(
    r for r in records
    if r["source_url"].endswith(".zip")
    and "#member=" not in r["source_url"]
)

original_file = PROJECT_ROOT / record["local_path"]
original_hash = record["content_sha256"]

document = {
    "url": record["source_url"],
    "filename": record["file_name"],
    "container_path": record["container_path"],
    "folder_id": record["container_id"],
    "folder_name": "Tariff Studies",
    "title": record["title"],
    "posting_date": record["posting_date"],
}

# Simulated replacement content, deliberately not a valid ZIP.
simulated_content = (
    b"SIMULATED REVISED DOCUMENT CONTENT "
    + str(time.time()).encode()
)

simulated_hash = hashlib.sha256(
    simulated_content
).hexdigest()

captured_records = []
created_files = []

scraper = spp_module.SPPScraper()

def fake_download(url, destination, headers=None):
    temporary_file = Path(destination).with_name(
        Path(destination).name + ".simulation.part"
    )

    temporary_file.parent.mkdir(parents=True, exist_ok=True)
    temporary_file.write_bytes(simulated_content)

    scraper.downloader.last_request_time = time.time()

    return {
        "status": "downloaded",
        "size": len(simulated_content),
        "sha256": simulated_hash,
        "etag": '"simulated-new-etag"',
        "last_modified": None,
        "temporary_file": temporary_file,
    }

# Prevent the test from writing to the real CSV.
original_add_document = spp_module.add_document

def capture_record(new_record):
    captured_records.append(new_record)
    return True

try:
    scraper.downloader.download = fake_download
    spp_module.add_document = capture_record

    print("Original file exists:", original_file.is_file())
    print("Original hash:", original_hash[:16])

    scraper.download_document(document)

    if captured_records:
        new_record = captured_records[0]
        new_file = PROJECT_ROOT / new_record["local_path"]
        created_files.append(new_file)

        print("\nSIMULATED REVISION RESULT")
        print("New file:", new_file.name)
        print("New hash:", new_record["content_sha256"][:16])
        print("Hash changed:", new_record["content_sha256"] != original_hash)
        print("Original still exists:", original_file.is_file())
        print("Original unchanged:", original_file.is_file() and
              hashlib.sha256(original_file.read_bytes()).hexdigest() == original_hash)

        print("CSV records captured:", len(captured_records))

    else:
        print("ERROR: No revised record was generated.")

finally:
    spp_module.add_document = original_add_document

    for path in created_files:
        path.unlink(missing_ok=True)

    print("\nTemporary test files cleaned up.")
