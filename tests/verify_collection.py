
import csv
import hashlib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = PROJECT_ROOT / "data" / "database" / "documents.csv"


def calculate_sha256(path):
    sha256 = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def main():
    with CSV_PATH.open(
        "r", newline="", encoding="utf-8-sig"
    ) as file:
        records = list(csv.DictReader(file))

    print(f"\nCSV records found: {len(records)}")

    passed = 0
    failed = 0

    for record in records:
        path = PROJECT_ROOT / record["local_path"]

        if not path.is_file():
            print(f"MISSING: {record['file_name']}")
            failed += 1
            continue

        actual_size = path.stat().st_size
        actual_hash = calculate_sha256(path)

        size_ok = actual_size == int(record["file_size_bytes"])
        hash_ok = actual_hash == record["content_sha256"]

        if size_ok and hash_ok:
            print(f"PASS: {record['file_name']}")
            passed += 1
        else:
            print(f"FAIL: {record['file_name']}")

            if not size_ok:
                print("  File size mismatch")

            if not hash_ok:
                print("  SHA-256 mismatch")

            failed += 1

    print("\n==============================")
    print("VERIFICATION SUMMARY")
    print("==============================")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Total:  {len(records)}")


if __name__ == "__main__":
    main()
