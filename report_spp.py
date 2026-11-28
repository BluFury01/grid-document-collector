
import csv
from collections import Counter
from datetime import datetime
from pathlib import Path

from scrapers.spp import SPPScraper


PROJECT_ROOT = Path(__file__).resolve().parent
REPORT_DIR = PROJECT_ROOT / "logs"


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    print("=" * 60)
    print("SPP DISCOVERY REPORT")
    print("=" * 60)

    scraper = SPPScraper()
    documents = scraper.discover()

    folder_counts = Counter(
        (doc["folder_id"], doc["folder_name"])
        for doc in documents
    )

    urls = [doc["url"] for doc in documents]

    duplicate_urls = [
        url
        for url, count in Counter(urls).items()
        if count > 1
    ]

    csv_path = REPORT_DIR / f"spp_discovery_{timestamp}.csv"
    txt_path = REPORT_DIR / f"spp_summary_{timestamp}.txt"

    if documents:
        with csv_path.open(
            "w",
            newline="",
            encoding="utf-8-sig",
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=list(documents[0].keys()),
            )
            writer.writeheader()
            writer.writerows(documents)

    with txt_path.open("w", encoding="utf-8") as file:
        file.write("SPP DOCUMENT DISCOVERY SUMMARY\n")
        file.write("=" * 40 + "\n\n")

        file.write(f"Generated: {datetime.now().isoformat()}\n")
        file.write(f"Documents discovered: {len(documents)}\n")
        file.write(f"Unique URLs: {len(set(urls))}\n")
        file.write(f"Duplicate URLs: {len(duplicate_urls)}\n\n")

        file.write("DOCUMENTS BY SOURCE FOLDER\n")
        file.write("-" * 40 + "\n")

        for (folder_id, folder_name), count in sorted(
            folder_counts.items(),
            key=lambda item: item[0][1].lower(),
        ):
            file.write(
                f"{folder_name} ({folder_id}): {count}\n"
            )

    print(f"\nDiscovery report: {csv_path}")
    print(f"Summary report:   {txt_path}")
    print(f"Documents:        {len(documents)}")
    print(f"Unique URLs:      {len(set(urls))}")
    print(f"Duplicate URLs:   {len(duplicate_urls)}")


if __name__ == "__main__":
    main()
