
import csv
import time
from pathlib import Path
from collections import Counter

from scrapers.spp import SPPScraper
from core.database import load_documents


PROJECT_ROOT = Path(__file__).resolve().parent
LOG_DIR = PROJECT_ROOT / "logs"
FAILURE_FILE = LOG_DIR / "spp_sample_failures.csv"

SAMPLE_SIZE = 25


def select_sample(documents, existing_records):
    existing_urls = {
        row["source_url"]
        for row in existing_records
        if row.get("source_iso") == "SPP"
    }

    selected = []
    selected_urls = set()
    used_extensions = set()
    used_folders = set()

    def add(document):
        url = document["url"]

        if url in selected_urls:
            return False

        selected.append(document)
        selected_urls.add(url)

        used_extensions.add(
            Path(document["filename"]).suffix.lower()
        )
        used_folders.add(document["folder_id"])

        return True

    # Include a ZIP to demonstrate archive extraction.
    zip_documents = [
        doc for doc in documents
        if Path(doc["filename"]).suffix.lower() == ".zip"
    ]

    if zip_documents:
        zip_documents.sort(
            key=lambda doc: doc["url"] in existing_urls
        )
        add(zip_documents[0])

    # Prefer new documents with varied formats and folders.
    new_documents = [
        doc for doc in documents
        if doc["url"] not in existing_urls
        and doc["url"] not in selected_urls
    ]

    for doc in new_documents:
        extension = Path(doc["filename"]).suffix.lower()

        if (
            extension not in used_extensions
            or doc["folder_id"] not in used_folders
        ):
            add(doc)

        if len(selected) >= SAMPLE_SIZE:
            break

    # Fill any remaining places.
    if len(selected) < SAMPLE_SIZE:
        for doc in documents:
            add(doc)

            if len(selected) >= SAMPLE_SIZE:
                break

    return selected


def save_failures(failures):
    if not failures:
        FAILURE_FILE.unlink(missing_ok=True)
        return

    with FAILURE_FILE.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["filename", "url", "error"],
        )
        writer.writeheader()
        writer.writerows(failures)


def existing_hashes(url):
    return {
        row.get("content_sha256")
        for row in load_documents()
        if (
            row.get("source_iso") == "SPP"
            and row.get("source_url") == url
        )
    }


def main():
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 55)
    print("       SPP PORTFOLIO SAMPLE COLLECTOR")
    print("=" * 55)

    scraper = SPPScraper()

    print("\nDiscovering current SPP documents...\n")
    documents = scraper.discover()

    if not documents:
        print("No eligible documents discovered.")
        return

    existing_records = load_documents()

    sample = select_sample(
        documents,
        existing_records,
    )

    if not sample:
        print("No documents selected.")
        return

    print(f"\nDiscovery records available: {len(documents)}")
    print(f"Sample selected: {len(sample)}")

    extensions = Counter(
        Path(doc["filename"]).suffix.lower()
        for doc in sample
    )

    print(f"File types: {dict(extensions)}")

    downloaded = 0
    unchanged = 0
    failed = []

    start_time = time.perf_counter()

    print("\nStarting collection...\n")

    for index, document in enumerate(sample, start=1):
        elapsed = time.perf_counter() - start_time

        print(
            f"\n[{index}/{len(sample)}] "
            f"Elapsed: {elapsed:.1f}s"
        )
        print(f"File: {document['filename']}")

        try:
            hashes_before = existing_hashes(document["url"])

            scraper.download_document(document)

            hashes_after = existing_hashes(document["url"])

            if hashes_after - hashes_before:
                downloaded += 1
            else:
                unchanged += 1

        except Exception as error:
            print(f"ERROR: {error}")

            failed.append({
                "filename": document["filename"],
                "url": document["url"],
                "error": str(error),
            })

    total_time = time.perf_counter() - start_time

    save_failures(failed)

    final_records = [
        row for row in load_documents()
        if row.get("source_iso") == "SPP"
    ]

    print("\n" + "=" * 55)
    print("              SAMPLE COMPLETE")
    print("=" * 55)

    print(f"Selected:          {len(sample)}")
    print(f"New versions:      {downloaded}")
    print(f"Unchanged:         {unchanged}")
    print(f"Failed:            {len(failed)}")
    print(f"Total time:        {total_time:.1f} seconds")
    print(f"SPP database rows: {len(final_records)}")

    if failed:
        print(f"\nFailure report: {FAILURE_FILE}")

    print("\nFinished.")


if __name__ == "__main__":
    main()
