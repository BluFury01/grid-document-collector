
from pathlib import Path

from core.database import load_documents
from core.utils import calculate_sha256

PROJECT_ROOT = Path(__file__).resolve().parent

records = load_documents()

print("SPP RECORD VALIDATION")
print("=" * 60)

valid = 0
missing = 0
hash_mismatch = 0

for record in records[-5:]:

    local_file = PROJECT_ROOT / record["local_path"]

    if not local_file.is_file():
        print(f"MISSING: {record['file_name']}")
        missing += 1
        continue

    actual_hash = calculate_sha256(local_file)

    if actual_hash != record["content_sha256"]:
        print(f"HASH MISMATCH: {record['file_name']}")
        hash_mismatch += 1
        continue

    print(f"OK: {record['file_name']}")
    print(f"    Size: {local_file.stat().st_size:,} bytes")
    print(f"    SHA-256: {actual_hash[:16]}")
    print(f"    ETag: {record.get('etag') or 'Not supplied'}")

    valid += 1

print("\n" + "=" * 60)
print(f"Valid files: {valid}")
print(f"Missing files: {missing}")
print(f"Hash mismatches: {hash_mismatch}")
print("=" * 60)
