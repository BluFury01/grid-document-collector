
import csv
import time
from pathlib import Path
from collections import Counter
from datetime import datetime

from config.pjm_sources import PJM_SOURCES
from scrapers.pjm import PJMScraper
from core.database import load_documents


PROJECT_ROOT = Path(__file__).resolve().parent
LOG_DIR = PROJECT_ROOT / "logs"

SAMPLE_SIZE_PER_COMMITTEE = 10


def save_csv(path, records, fields):
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fields,
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(records)


def select_sample(documents, existing_records):
    existing_urls = {
        row["source_url"]
        for row in existing_records
        if row.get("source_iso") == "PJM"
    }

    selected = []
    selected_urls = set()

    def add(document):
        url = document["url"]

        if url in existing_urls or url in selected_urls:
            return False

        selected.append(document)
        selected_urls.add(url)
        return True

    # First, select one document from each available file format.
    extensions = sorted({
        doc["extension"]
        for doc in documents
    })

    for extension in extensions:
        matching = [
            doc for doc in documents
            if doc["extension"] == extension
        ]

        matching.sort(
            key=lambda doc: doc["meeting_date"]
        )

        if matching:
            add(matching[0])

        if len(selected) >= SAMPLE_SIZE_PER_COMMITTEE:
            return selected

    # Next, diversify by meeting date.
    used_dates = {
        doc["meeting_date"] for doc in selected
    }

    for document in documents:
        meeting_date = document["meeting_date"]

        if meeting_date not in used_dates:
            if add(document):
                used_dates.add(meeting_date)

        if len(selected) >= SAMPLE_SIZE_PER_COMMITTEE:
            return selected

    # Fill any remaining places.
    for document in documents:
        add(document)

        if len(selected) >= SAMPLE_SIZE_PER_COMMITTEE:
            break

    return selected


def main():
    print("=" * 65)
    print("             PJM PORTFOLIO SAMPLE COLLECTOR")
    print("=" * 65)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    discovery_file = (
        LOG_DIR / f"pjm_discovery_{timestamp}.csv"
    )

    failure_file = (
        LOG_DIR / f"pjm_sample_failures_{timestamp}.csv"
    )

    scraper = PJMScraper()

    all_documents = []

    print("\nPHASE 1: DISCOVERY")
    print("-" * 65)

    for source in PJM_SOURCES:
        documents = scraper.discover_committee(source)
        all_documents.extend(documents)

    discovery_fields = [
        "committee",
        "container_id",
        "container_path",
        "title",
        "filename",
        "extension",
        "meeting_date",
        "url",
    ]

    save_csv(
        discovery_file,
        all_documents,
        discovery_fields,
    )

    print("\nDISCOVERY SUMMARY")
    print("-" * 65)
    print(f"Total unique documents: {len(all_documents)}")
    print(f"Discovery report: {discovery_file}")

    for committee in ["TEAC", "MRC"]:
        count = sum(
            doc["committee"] == committee
            for doc in all_documents
        )
        print(f"{committee}: {count}")

    print("\nFile formats:")

    extensions = Counter(
        doc["extension"] or "(none)"
        for doc in all_documents
    )

    for extension, count in sorted(extensions.items()):
        print(f"  {extension}: {count}")

    print("\nPHASE 2: SAMPLE SELECTION")
    print("-" * 65)

    existing_records = load_documents()

    selected = []

    for committee in ["TEAC", "MRC"]:
        committee_documents = [
            doc for doc in all_documents
            if doc["committee"] == committee
        ]

        sample = select_sample(
            committee_documents,
            existing_records,
        )

        selected.extend(sample)

        print(
            f"{committee}: {len(sample)} documents selected"
        )

        for document in sample:
            print(
                f"  {document['extension'] or '(none)':8} "
                f"{document['filename']}"
            )

    if not selected:
        print("\nNo new documents selected.")
        print("The PJM sample may already have been collected.")
        return

    print(f"\nTotal sample size: {len(selected)}")

    print("\nPHASE 3: DOWNLOAD")
    print("-" * 65)

    successful = 0
    unchanged = 0
    duplicates = 0
    failures = []

    start_time = time.perf_counter()

    for index, document in enumerate(selected, start=1):
        print(
            f"\n[{index}/{len(selected)}] "
            f"{document['committee']} - "
            f"{document['filename']}"
        )

        try:
            result = scraper.download_document(document)

            if result == "downloaded":
                successful += 1
            elif result == "unchanged":
                unchanged += 1
            elif result == "duplicate":
                duplicates += 1

            print(f"Result: {result}")

        except Exception as error:
            print(f"ERROR: {error}")

            failures.append({
                "committee": document["committee"],
                "filename": document["filename"],
                "url": document["url"],
                "error": str(error),
            })

    elapsed = time.perf_counter() - start_time

    if failures:
        save_csv(
            failure_file,
            failures,
            ["committee", "filename", "url", "error"],
        )

    final_records = load_documents()

    spp_count = sum(
        row.get("source_iso") == "SPP"
        for row in final_records
    )

    pjm_count = sum(
        row.get("source_iso") == "PJM"
        for row in final_records
    )

    print("\n" + "=" * 65)
    print("                 PJM COLLECTION COMPLETE")
    print("=" * 65)

    print(f"Discovered:             {len(all_documents)}")
    print(f"Selected:               {len(selected)}")
    print(f"Downloaded:             {successful}")
    print(f"Unchanged:              {unchanged}")
    print(f"Duplicates:             {duplicates}")
    print(f"Failed:                 {len(failures)}")
    print(f"Download time:          {elapsed:.1f} seconds")

    print("\nCOMBINED DATABASE")
    print("-" * 65)
    print(f"SPP records:            {spp_count}")
    print(f"PJM records:            {pjm_count}")
    print(f"Total metadata records:  {len(final_records)}")

    print(f"\nDiscovery report: {discovery_file}")

    if failures:
        print(f"Failure report:   {failure_file}")


if __name__ == "__main__":
    main()
