
import csv
import os
import tempfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_ROOT / "data" / "database" / "documents.csv"

CSV_FIELDS = [
    "source_iso",
    "source_key",
    "source_url",
    "file_name",
    "file_extension",
    "file_size_bytes",
    "content_sha256",
    "title",
    "posting_date",
    "container_id",
    "container_path",
    "meeting_date",
    "parent_zip",
    "local_path",
    "crawl_timestamp",
    "etag",
    "last_modified",
]


def load_documents():
    if not DATABASE_PATH.exists():
        return []

    with DATABASE_PATH.open(
        "r", newline="", encoding="utf-8-sig"
    ) as file:
        return list(csv.DictReader(file))


def save_documents(documents):
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            newline="",
            encoding="utf-8-sig",
            dir=DATABASE_PATH.parent,
            prefix="documents_",
            suffix=".tmp",
            delete=False,
        ) as file:
            temporary_path = Path(file.name)

            writer = csv.DictWriter(
                file,
                fieldnames=CSV_FIELDS,
                extrasaction="ignore",
            )

            writer.writeheader()

            for document in documents:
                row = {
                    field: document.get(field, "")
                    for field in CSV_FIELDS
                }
                writer.writerow(row)

        # Replace the database only after the new file is complete.
        os.replace(temporary_path, DATABASE_PATH)

    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()


def add_document(new_document):
    documents = load_documents()

    # Avoid registering the same source URL and content twice.
    for existing in documents:
        if (
            existing.get("source_url") == new_document.get("source_url")
            and existing.get("content_sha256")
            == new_document.get("content_sha256")
        ):
            return False

    record = {
        field: new_document.get(field, "")
        for field in CSV_FIELDS
    }

    documents.append(record)
    save_documents(documents)

    return True


def update_document_validators(
    source_url,
    content_sha256,
    etag=None,
    last_modified=None,
):
    """
    Update HTTP validators for an existing document version.
    Does not create a new version or change its content hash.
    """

    documents = load_documents()
    updated = False

    for record in reversed(documents):
        if (
            record.get("source_url") == source_url
            and record.get("content_sha256") == content_sha256
        ):
            if etag:
                record["etag"] = etag

            if last_modified:
                record["last_modified"] = last_modified

            updated = True
            break

    if updated:
        save_documents(documents)

    return updated
