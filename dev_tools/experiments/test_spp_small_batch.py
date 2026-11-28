
from core.database import load_documents
from scrapers.spp import SPPScraper

scraper = SPPScraper()

print("Starting SPP discovery...")
documents = scraper.discover()

print(f"\nTotal eligible documents discovered: {len(documents)}")

# Select a small batch for the first real download test.
batch = documents[:5]

print("\nSELECTED DOCUMENTS")
for index, document in enumerate(batch, start=1):
    print(f"{index}. {document['filename']}")
    print(f"   Folder: {document['container_path']}")
    print(f"   URL: {document['url']}")

before = len(load_documents())

print("\nStarting downloads...")

successful = 0
failed = 0

for document in batch:
    print(f"\nProcessing: {document['filename']}")

    try:
        scraper.download_document(document)
        successful += 1
    except Exception as error:
        failed += 1
        print(f"ERROR: {error}")

after_records = load_documents()

print("\n====================================")
print("SMALL BATCH RESULTS")
print("====================================")
print(f"Documents selected: {len(batch)}")
print(f"Processing completed: {successful}")
print(f"Errors: {failed}")
print(f"CSV records before: {before}")
print(f"CSV records after: {len(after_records)}")
print(f"New CSV records: {len(after_records) - before}")
print("====================================")
