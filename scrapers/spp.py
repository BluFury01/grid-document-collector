
import time
import zipfile
import hashlib
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import urljoin, urlparse, unquote, parse_qs, quote

import requests
from bs4 import BeautifulSoup

from config.settings import (
    SPP_BASE_URL,
    SINCE_DATE,
    REQUEST_DELAY_SECONDS,
    REQUEST_TIMEOUT_SECONDS,
    ZIP_MAX_FILES,
    ZIP_MAX_MEMBER_SIZE_BYTES,
    ZIP_MAX_TOTAL_SIZE_BYTES,
)
from config.spp_sources import SPP_SOURCES, SPP_SPECIAL_RULES
from core.database import (
    add_document,
    load_documents,
    update_document_validators,
)
from core.downloader import Downloader
from core.utils import calculate_sha256, safe_filename, file_extension


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SPP_DOWNLOAD_ROOT = PROJECT_ROOT / "data" / "downloads" / "SPP"


class SPPScraper:

    def __init__(self):
        self.session = requests.Session()

        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (compatible; DocumentCollector/1.0)"
        })

        self.last_request_time = 0

        self.downloader = Downloader(
            session=self.session,
            delay_seconds=REQUEST_DELAY_SECONDS,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )

    # ---------------------------------------------------------
    # HTTP REQUESTS
    # ---------------------------------------------------------

    def get_page(self, url):
        elapsed = time.time() - self.last_request_time

        if elapsed < REQUEST_DELAY_SECONDS:
            time.sleep(REQUEST_DELAY_SECONDS - elapsed)

        print(f"Reading: {url}")

        response = self.session.get(
            url,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )

        self.last_request_time = time.time()
        self.downloader.last_request_time = self.last_request_time

        response.raise_for_status()

        return BeautifulSoup(response.text, "lxml")

    # ---------------------------------------------------------
    # DATE HANDLING
    # ---------------------------------------------------------

    @staticmethod
    def parse_posting_date(item):

        date_element = item.find("small")

        if not date_element:
            return None

        raw_date = date_element.get_text(" ", strip=True)

        formats = [
            "%b %d %Y",
            "%B %d %Y",
            "%b %d, %Y",
            "%B %d, %Y",
        ]

        for date_format in formats:
            try:
                return datetime.strptime(
                    raw_date,
                    date_format,
                ).date()

            except ValueError:
                continue

        print(f"  Could not parse posting date: {raw_date}")

        return None

    # ---------------------------------------------------------
    # URL / FILENAME HELPERS
    # ---------------------------------------------------------

    @staticmethod
    def get_filename(url):
        return unquote(urlparse(url).path.split("/")[-1])

    @staticmethod
    def get_folder_id(href):
        query = parse_qs(urlparse(href).query)
        folder_ids = query.get("id", [])
        return folder_ids[0] if folder_ids else None

    @staticmethod
    def source_key_from_url(url):

        parts = (
            urlparse(url)
            .path
            .strip("/")
            .split("/")
        )

        try:
            document_index = parts.index("Documents")
            return parts[document_index + 1]

        except (ValueError, IndexError):
            return urlparse(url).path

    # ---------------------------------------------------------
    # FOLDER DISCOVERY
    # ---------------------------------------------------------

    def inspect_folder(
        self,
        folder_id,
        folder_name,
        mode="all",
        container_path=None,
        visited=None,
    ):

        if visited is None:
            visited = set()

        if folder_id in visited:
            print(f"  Already visited folder: {folder_id}")
            return []

        visited.add(folder_id)

        if container_path is None:
            container_path = folder_name

        url = (
            f"{SPP_BASE_URL}/spp-documents-filings/"
            f"?id={folder_id}"
        )

        print(
            f"\nChecking folder: "
            f"{container_path} ({folder_id})"
        )

        soup = self.get_page(url)
        entries = soup.select("div.doc")

        print(f"  Listing entries found: {len(entries)}")

        eligible = []
        special_rule = SPP_SPECIAL_RULES.get(folder_id)

        for item in entries:

            classes = item.get("class", [])
            link = item.find("a", href=True)

            if not link:
                continue

            # SUBFOLDER
            if "doc-folder" in classes:

                child_id = self.get_folder_id(link["href"])

                if not child_id:
                    continue

                if mode == "special_root":

                    allowed_subfolders = (
                        special_rule["allowed_subfolders"]
                    )

                    if child_id not in allowed_subfolders:
                        continue

                    child_name = allowed_subfolders[child_id]

                else:

                    child_name = link.get_text(
                        " ",
                        strip=True,
                    ) or child_id

                child_path = f"{container_path} > {child_name}"

                eligible.extend(
                    self.inspect_folder(
                        folder_id=child_id,
                        folder_name=child_name,
                        mode="all",
                        container_path=child_path,
                        visited=visited,
                    )
                )

                continue

            # DOCUMENT
            document_url = urljoin(url, link["href"])

            if "/Documents/" not in document_url:
                continue

            filename = self.get_filename(document_url)

            if mode == "special_root":

                prefix = special_rule["direct_file_prefix"]

                if not filename.upper().startswith(prefix.upper()):
                    continue

            posting_date = self.parse_posting_date(item)

            if posting_date and posting_date < SINCE_DATE:
                continue

            title = link.get_text(" ", strip=True)

            if not title:
                title = Path(filename).stem

            eligible.append({
                "folder_id": folder_id,
                "folder_name": folder_name,
                "container_path": container_path,
                "filename": filename,
                "title": title,
                "url": document_url,
                "posting_date": (
                    posting_date.isoformat()
                    if posting_date else None
                ),
            })

        print(f"  Eligible documents found: {len(eligible)}")

        return eligible

    # ---------------------------------------------------------
    # DISCOVER ALL SPP SOURCES
    # ---------------------------------------------------------

    def discover(self):

        documents = []
        visited_folders = set()

        print(
            f"\nConfigured SPP source folders: "
            f"{len(SPP_SOURCES)}"
        )

        for index, source in enumerate(SPP_SOURCES, start=1):

            print(f"\nSOURCE {index}/{len(SPP_SOURCES)}")

            folder_id = source["id"]
            folder_name = source["name"]

            mode = (
                "special_root"
                if folder_id in SPP_SPECIAL_RULES
                else "all"
            )

            documents.extend(
                self.inspect_folder(
                    folder_id=folder_id,
                    folder_name=folder_name,
                    mode=mode,
                    container_path=folder_name,
                    visited=visited_folders,
                )
            )

        unique_documents = {
            document["url"]: document
            for document in documents
        }

        result = list(unique_documents.values())

        print("\n------------------------------------")
        print("SPP DISCOVERY SUMMARY")
        print("------------------------------------")
        print(f"Configured folders: {len(SPP_SOURCES)}")
        print(f"Folders visited: {len(visited_folders)}")
        print(f"Unique eligible documents: {len(result)}")
        print("------------------------------------")

        return result

    # ---------------------------------------------------------
    # CSV METADATA RECORD
    # ---------------------------------------------------------

    def create_record(
        self,
        document,
        local_path,
        size,
        sha256,
        source_key=None,
        source_url=None,
        parent_zip=None,
        etag=None,
        last_modified=None,
    ):

        filename = Path(local_path).name

        if parent_zip:
            title = Path(filename).stem
        else:
            title = document.get("title") or Path(filename).stem

        return {
            "source_iso": "SPP",
            "source_key": (
                source_key
                or self.source_key_from_url(document["url"])
            ),
            "source_url": source_url or document["url"],
            "file_name": filename,
            "file_extension": file_extension(filename),
            "file_size_bytes": size,
            "content_sha256": sha256,
            "title": title,
            "posting_date": document["posting_date"] or "",
            "container_id": document["folder_id"],
            "container_path": document.get(
                "container_path",
                document["folder_name"],
            ),
            "meeting_date": "",
            "parent_zip": parent_zip or "",
            "local_path": str(
                Path(local_path).relative_to(PROJECT_ROOT)
            ).replace("\\", "/"),
            "crawl_timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "etag": etag or "",
            "last_modified": last_modified or "",
        }

    # ---------------------------------------------------------
    # VERSION LOOKUP
    # ---------------------------------------------------------

    def get_existing_version(self, source_url):

        for record in reversed(load_documents()):

            if record.get("source_url") != source_url:
                continue

            local_file = PROJECT_ROOT / record["local_path"]

            if local_file.is_file():
                return record, local_file

        return None, None

    @staticmethod
    def get_versioned_path(original_path, version):

        original_path = Path(original_path)

        return original_path.with_name(
            f"{original_path.stem}__v{version}"
            f"{original_path.suffix}"
        )

    def get_new_version_path(self, original_path):

        version = 2

        while True:

            candidate = self.get_versioned_path(
                original_path,
                version,
            )

            if not candidate.exists():
                return candidate

            version += 1

    # ---------------------------------------------------------
    # DOWNLOAD DOCUMENT / REVISION CHECK
    # ---------------------------------------------------------

    def download_document(self, document):

        folder_parts = [
            safe_filename(part.strip())
            for part in document["container_path"].split(">")
        ]

        filename = safe_filename(document["filename"])

        destination = (
            SPP_DOWNLOAD_ROOT
            .joinpath(*folder_parts)
            / filename
        )

        existing_record, existing_file = (
            self.get_existing_version(document["url"])
        )

        request_headers = {}

        if existing_record:

            if existing_record.get("etag"):
                request_headers["If-None-Match"] = (
                    existing_record["etag"]
                )

            if existing_record.get("last_modified"):
                request_headers["If-Modified-Since"] = (
                    existing_record["last_modified"]
                )

        # Synchronise the request delay with page reads.
        self.downloader.last_request_time = self.last_request_time

        result = self.downloader.download(
            document["url"],
            destination,
            headers=request_headers,
        )

        self.last_request_time = self.downloader.last_request_time

        # Server confirmed the existing version is unchanged.
        if result["status"] == "unchanged":

            update_document_validators(
                source_url=document["url"],
                content_sha256=existing_record["content_sha256"],
                etag=result.get("etag"),
                last_modified=result.get("last_modified"),
            )

            print(f"Unchanged: {filename}")
            return

        temporary_file = result["temporary_file"]

        # Compare downloaded content with the existing version.
        if existing_record and result["sha256"] == existing_record["content_sha256"]:

            temporary_file.unlink(missing_ok=True)

            update_document_validators(
                source_url=document["url"],
                content_sha256=existing_record["content_sha256"],
                etag=result.get("etag"),
                last_modified=result.get("last_modified"),
            )

            print(f"Unchanged content: {filename}")
            return

        # First version uses the original filename.
        # Revisions get a separate versioned filename.
        if existing_record:
            final_path = self.get_new_version_path(destination)
            print(f"REVISED DOCUMENT: {filename}")
        else:
            final_path = destination

            if final_path.exists():
                final_path = self.get_new_version_path(destination)

        temporary_file.replace(final_path)

        record = self.create_record(
            document=document,
            local_path=final_path,
            size=result["size"],
            sha256=result["sha256"],
            etag=result.get("etag"),
            last_modified=result.get("last_modified"),
        )

        if add_document(record):
            print(f"  Registered: {final_path.name}")

        # Extract ZIP files while retaining every ZIP version.
        # Extract actual .zip archives only.
        if (
            final_path.suffix.lower() == ".zip"
            and zipfile.is_zipfile(final_path)
        ):

            self.extract_zip(
                final_path,
                document,
            )

    # ---------------------------------------------------------
    # ZIP EXTRACTION
    # ---------------------------------------------------------


    
    def extract_zip(self, zip_path, document):

        print(f"\nExtracting ZIP: {zip_path.name}")

        extraction_root = (
            zip_path.parent
            / "extracted"
            / zip_path.stem
        )

        with zipfile.ZipFile(zip_path, "r") as archive:

            members = [
                member
                for member in archive.infolist()
                if not member.is_dir()
            ]

            # Check archive limits before extracting anything.
            if len(members) > ZIP_MAX_FILES:
                raise ValueError(
                    f"ZIP contains too many files: {len(members)}"
                )

            declared_total = sum(member.file_size for member in members)

            if declared_total > ZIP_MAX_TOTAL_SIZE_BYTES:
                raise ValueError(
                    "ZIP exceeds maximum total uncompressed size"
                )

            extracted_total = 0

            for member in members:

                if member.file_size > ZIP_MAX_MEMBER_SIZE_BYTES:
                    print(f"  Skipping oversized member: {member.filename}")
                    continue

                member_path = PurePosixPath(member.filename)

                if (
                    member_path.is_absolute()
                    or ".." in member_path.parts
                ):
                    print(f"  Skipping unsafe ZIP path: {member.filename}")
                    continue

                unix_mode = member.external_attr >> 16

                if (unix_mode & 0o170000) == 0o120000:
                    print(f"  Skipping symbolic link: {member.filename}")
                    continue

                safe_parts = [
                    safe_filename(part)
                    for part in member_path.parts
                    if part not in ("", ".")
                ]

                if not safe_parts:
                    continue

                member_name = member.filename.replace("\\", "/")

                member_url = (
                    document["url"]
                    + "#member="
                    + quote(member_name, safe="/")
                )

                output_path = extraction_root.joinpath(*safe_parts)
                output_path.parent.mkdir(parents=True, exist_ok=True)

                temporary_path = output_path.with_name(
                    output_path.name + ".part"
                )

                digest = hashlib.sha256()
                member_size = 0

                try:
                    with archive.open(member) as source:
                        with temporary_path.open("wb") as target:

                            while True:

                                chunk = source.read(1024 * 1024)

                                if not chunk:
                                    break

                                member_size += len(chunk)
                                extracted_total += len(chunk)

                                # Enforce limits against actual extracted data.
                                if member_size > ZIP_MAX_MEMBER_SIZE_BYTES:
                                    raise ValueError(
                                        f"Member exceeded size limit: {member_name}"
                                    )

                                if extracted_total > ZIP_MAX_TOTAL_SIZE_BYTES:
                                    raise ValueError(
                                        "Archive exceeded total extraction limit"
                                    )

                                target.write(chunk)
                                digest.update(chunk)

                    # Verify actual extraction size against ZIP metadata.
                    if member_size != member.file_size:
                        raise ValueError(
                            f"Extracted size mismatch: {member_name}"
                        )

                    member_hash = digest.hexdigest()

                    existing_record, existing_file = (
                        self.get_existing_version(member_url)
                    )

                    if (
                        existing_record
                        and existing_record["content_sha256"] == member_hash
                    ):
                        temporary_path.unlink(missing_ok=True)
                        print(f"  Unchanged member: {member_name}")
                        continue

                    if output_path.exists():
                        output_path = self.get_new_version_path(output_path)

                    temporary_path.replace(output_path)

                    parent_relative_path = str(
                        zip_path.relative_to(PROJECT_ROOT)
                    ).replace("\\", "/")

                    record = self.create_record(
                        document=document,
                        local_path=output_path,
                        size=member_size,
                        sha256=member_hash,
                        source_key=(
                            self.source_key_from_url(document["url"])
                            + "::"
                            + member_name
                        ),
                        source_url=member_url,
                        parent_zip=parent_relative_path,
                    )

                    if add_document(record):
                        print(f"  Extracted and registered: {member_name}")
                    else:
                        print(f"  Duplicate record skipped: {member_name}")
                        output_path.unlink(missing_ok=True)

                except Exception:
                    temporary_path.unlink(missing_ok=True)
                    raise



    # ---------------------------------------------------------
    # MAIN EXECUTION
    # ---------------------------------------------------------

    def run(self):

        print("\n====================================")
        print("SPP DOCUMENT COLLECTION")
        print("====================================")

        documents = self.discover()

        print(f"\nEligible documents found: {len(documents)}")

        for document in documents:

            print(f"\nProcessing: {document['filename']}")

            try:
                self.download_document(document)

            except Exception as error:
                print(
                    f"ERROR processing {document['filename']}: {error}"
                )

        print("\n====================================")
        print("SPP COLLECTION COMPLETE")
        print("====================================")

        records = load_documents()

        spp_records = [
            record
            for record in records
            if record["source_iso"] == "SPP"
        ]

        print(f"SPP CSV records: {len(spp_records)}")

        print(
            f"CSV location: "
            f"{PROJECT_ROOT / 'data' / 'database' / 'documents.csv'}"
        )


if __name__ == "__main__":
    scraper = SPPScraper()
    documents = scraper.discover()
    print(f"\nTEST COMPLETE: {len(documents)} documents discovered.")
