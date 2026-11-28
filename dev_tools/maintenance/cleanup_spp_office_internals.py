
import shutil
from pathlib import Path
from datetime import datetime

from core.database import (
    DATABASE_PATH,
    load_documents,
    save_documents,
)

PROJECT_ROOT = Path(__file__).resolve().parent

OFFICE_EXTENSIONS = {".docx", ".xlsx", ".pptx"}


def main():
    documents = load_documents()

    bad_records = [
        row for row in documents
        if row.get("source_iso") == "SPP"
        and Path(row.get("parent_zip", "")).suffix.lower()
        in OFFICE_EXTENSIONS
    ]

    if not bad_records:
        print("No incorrectly extracted Office records found.")
        return

    print(f"Records to remove: {len(bad_records)}")

    # Back up the database before changing anything.
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    backup_path = DATABASE_PATH.with_name(
        f"{DATABASE_PATH.stem}_before_cleanup_{timestamp}"
        f"{DATABASE_PATH.suffix}"
    )

    shutil.copy2(DATABASE_PATH, backup_path)

    print(f"Database backup: {backup_path}")

    removed_files = 0
    missing_files = 0

    for record in bad_records:
        relative_path = record.get("local_path", "")

        if not relative_path:
            continue

        file_path = (PROJECT_ROOT / relative_path).resolve()

        # Safety check: never delete anything outside the project.
        if not file_path.is_relative_to(PROJECT_ROOT.resolve()):
            raise RuntimeError(
                f"Unsafe path detected: {file_path}"
            )

        if file_path.is_file():
            file_path.unlink()
            removed_files += 1
        else:
            missing_files += 1

    bad_ids = {id(row) for row in bad_records}

    cleaned_documents = [
        row for row in documents
        if id(row) not in bad_ids
    ]

    save_documents(cleaned_documents)

    remaining_spp = [
        row for row in cleaned_documents
        if row.get("source_iso") == "SPP"
    ]

    print("\nCLEANUP COMPLETE")
    print("---------------------------")
    print(f"Database records removed: {len(bad_records)}")
    print(f"Files deleted:            {removed_files}")
    print(f"Files already missing:    {missing_files}")
    print(f"Remaining SPP records:    {len(remaining_spp)}")
    print(f"Backup preserved:         {backup_path.name}")


if __name__ == "__main__":
    main()
