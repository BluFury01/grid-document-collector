
import csv
from pathlib import Path
from datetime import datetime
from collections import Counter

from config.pjm_sources import PJM_SOURCES
from scrapers.pjm import PJMScraper


PROJECT_ROOT = Path(__file__).resolve().parent
LOG_DIR = PROJECT_ROOT / "logs"


def main():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = LOG_DIR / f"pjm_discovery_{timestamp}.csv"

    scraper = PJMScraper()
    all_documents = []

    print("PJM DISCOVERY REFRESH")
    print("=" * 60)

    for source in PJM_SOURCES:
        documents = scraper.discover_committee(source)
        all_documents.extend(documents)

    fields = [
        "committee",
        "container_id",
        "container_path",
        "title",
        "filename",
        "extension",
        "meeting_date",
        "url",
    ]

    LOG_DIR.mkdir(parents=True, exist_ok=True)

    with output_file.open(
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
        writer.writerows(all_documents)

    print("\nDISCOVERY RESULTS")
    print("-" * 60)
    print(f"Total documents: {len(all_documents)}")

    for committee in ["TEAC", "MRC"]:
        count = sum(
            doc["committee"] == committee
            for doc in all_documents
        )
        print(f"{committee}: {count}")

    print("\nTITLE QUALITY")
    print("-" * 60)

    generic_titles = {
        "pdf", "doc", "docx", "xls", "xlsx",
        "download", "view",
    }

    generic_count = sum(
        doc["title"].strip().lower() in generic_titles
        for doc in all_documents
    )

    print(f"Generic titles: {generic_count}")
    print(f"Filename-based titles: {len(all_documents) - generic_count}")

    print(f"\nReport saved: {output_file}")


if __name__ == "__main__":
    main()
