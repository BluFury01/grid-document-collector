
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse, unquote
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

from config.pjm_sources import (
    PJM_BASE_URL,
    PJM_SOURCES,
    PJM_MATERIALS_ENDPOINT,
    PJM_COLLECTION_YEAR,
    PJM_REQUEST_DELAY_SECONDS,
    PJM_REQUEST_TIMEOUT_SECONDS,
)
from core.downloader import Downloader
from core.database import (
    add_document,
    load_documents,
    update_document_validators,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOWNLOAD_ROOT = PROJECT_ROOT / "data" / "downloads" / "PJM"

USER_AGENT = "Mozilla/5.0 (compatible; DocumentCollector/1.0)"


class PJMScraper:

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": USER_AGENT
        })

        self.last_request_time = 0

        self.downloader = Downloader(
            session=self.session,
            delay_seconds=PJM_REQUEST_DELAY_SECONDS,
            timeout=PJM_REQUEST_TIMEOUT_SECONDS,
        )

        self.robots = RobotFileParser()
        self.robots.set_url(f"{PJM_BASE_URL}/robots.txt")

        self._load_robots()

    def _load_robots(self):
        print("Checking PJM robots.txt...")

        response = self.session.get(
            f"{PJM_BASE_URL}/robots.txt",
            timeout=PJM_REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()

        self.robots.parse(response.text.splitlines())

        print("robots.txt loaded.")

    def _allowed(self, url):
        if not self.robots.can_fetch(USER_AGENT, url):
            raise RuntimeError(
                f"URL disallowed by robots.txt: {url}"
            )

    def _wait(self):
        elapsed = time.time() - self.last_request_time

        if elapsed < PJM_REQUEST_DELAY_SECONDS:
            time.sleep(PJM_REQUEST_DELAY_SECONDS - elapsed)

    def _get(self, url, **kwargs):
        self._allowed(url)
        self._wait()

        response = self.session.get(
            url,
            timeout=PJM_REQUEST_TIMEOUT_SECONDS,
            **kwargs,
        )

        self.last_request_time = time.time()
        self.downloader.last_request_time = self.last_request_time

        response.raise_for_status()
        return response

    def _post(self, url, **kwargs):
        self._allowed(url)
        self._wait()

        response = self.session.post(
            url,
            timeout=PJM_REQUEST_TIMEOUT_SECONDS,
            **kwargs,
        )

        self.last_request_time = time.time()
        self.downloader.last_request_time = self.last_request_time

        response.raise_for_status()
        return response

    @staticmethod
    def extract_meeting_date(url):
        parts = urlparse(url).path.strip("/").split("/")

        for part in parts:
            date_part = part[:8]

            if len(date_part) == 8 and date_part.isdigit():
                try:
                    return datetime.strptime(
                        date_part, "%Y%m%d"
                    ).date().isoformat()
                except ValueError:
                    continue

        return ""

    @staticmethod
    def extract_filename(url):
        filename = unquote(
            Path(urlparse(url).path).name
        )

        # Prevent path traversal or invalid local filenames.
        filename = filename.replace("/", "_").replace("\\", "_")
        filename = re.sub(r'[<>:"|?*]', "_", filename)

        return filename or "unnamed_document"

    def discover_committee(self, source):
        committee = source["committee"]

        print(f"\nDiscovering {committee} materials...")

        page_response = self._get(source["page_url"])

        soup = BeautifulSoup(
            page_response.text,
            "lxml",
        )

        container = soup.find(
            id="meeting-materials-container"
        )

        if not container:
            raise RuntimeError(
                f"{committee}: meeting materials container not found"
            )

        actual_id = container.get("data-committee-id")

        if actual_id != source["committee_id"]:
            raise RuntimeError(
                f"{committee}: committee ID mismatch. "
                f"Expected {source['committee_id']}, got {actual_id}"
            )

        response = self._post(
            PJM_MATERIALS_ENDPOINT,
            data={
                "committeeId": actual_id,
                "searchTerm": "",
                "year": PJM_COLLECTION_YEAR,
                "isAnnualMeeting": "false",
            },
            headers={
                "Referer": source["page_url"],
            },
        )

        fragment = BeautifulSoup(
            response.text,
            "lxml",
        )

        documents = {}

        for link in fragment.find_all("a", href=True):
            href = link["href"].strip()

            if not href.startswith(
                "/-/media/DotCom/committees-groups/"
            ):
                continue

            full_url = urljoin(PJM_BASE_URL, href)

            if urlparse(full_url).netloc != urlparse(PJM_BASE_URL).netloc:
                continue

            self._allowed(full_url)

            filename = self.extract_filename(full_url)

            if not filename:
                continue

            extension = Path(filename).suffix.lower().lstrip(".")

            documents[full_url] = {
                "source_iso": "PJM",
                "committee": committee,
                "container_id": source["container_id"],
                "container_path": source["container_path"],
                "title": (
                    link.get("title")
                    or link.get("aria-label")
                    or (
                        Path(filename).stem.replace("-", " ").replace("_", " ")
                        if link.get_text(" ", strip=True).strip().lower()
                        in {"pdf", "doc", "docx", "xls", "xlsx", "download", "view"}
                        else link.get_text(" ", strip=True)
                    )
                ),
                "filename": filename,
                "extension": extension,
                "meeting_date": self.extract_meeting_date(full_url),
                "url": full_url,
            }

        results = list(documents.values())

        print(
            f"{committee}: {len(results)} unique documents discovered"
        )

        return results

    def get_existing_version(self, source_url):
        records = load_documents()

        for record in reversed(records):
            if (
                record.get("source_iso") == "PJM"
                and record.get("source_url") == source_url
            ):
                local_path = record.get("local_path", "")

                if local_path:
                    path = PROJECT_ROOT / local_path

                    if path.is_file():
                        return record

        return None

    def get_destination(self, document):
        committee = document["committee"]
        meeting_date = document["meeting_date"] or "undated"

        return (
            DOWNLOAD_ROOT
            / committee
            / meeting_date[:4]
            / meeting_date
            / document["filename"]
        )

    @staticmethod
    def get_revision_path(path):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        return path.with_name(
            f"{path.stem}__revision_{timestamp}{path.suffix}"
        )

    def download_document(self, document):
        url = document["url"]
        existing = self.get_existing_version(url)

        destination = self.get_destination(document)

        headers = {}

        if existing:
            if existing.get("etag"):
                headers["If-None-Match"] = existing["etag"]

            if existing.get("last_modified"):
                headers["If-Modified-Since"] = existing["last_modified"]

        self.downloader.last_request_time = self.last_request_time

        result = self.downloader.download(
            url,
            destination,
            headers=headers,
        )

        self.last_request_time = self.downloader.last_request_time

        if result["status"] == "unchanged":
            update_document_validators(
                url,
                existing["content_sha256"],
                result.get("etag"),
                result.get("last_modified"),
            )
            return "unchanged"

        temporary_file = result["temporary_file"]
        new_hash = result["sha256"]

        if existing and new_hash == existing.get("content_sha256"):
            temporary_file.unlink(missing_ok=True)

            update_document_validators(
                url,
                new_hash,
                result.get("etag"),
                result.get("last_modified"),
            )

            return "unchanged"

        if existing:
            destination = self.get_revision_path(destination)

        destination.parent.mkdir(parents=True, exist_ok=True)

        if destination.exists():
            destination = self.get_revision_path(destination)

        temporary_file.replace(destination)

        relative_path = destination.relative_to(
            PROJECT_ROOT
        ).as_posix()

        record = {
            "source_iso": "PJM",
            "source_key": urlparse(url).path,
            "source_url": url,
            "file_name": document["filename"],
            "file_extension": document["extension"],
            "file_size_bytes": result["size"],
            "content_sha256": new_hash,
            "title": document["title"],
            "posting_date": "",
            "container_id": document["container_id"],
            "container_path": document["container_path"],
            "meeting_date": document["meeting_date"],
            "parent_zip": "",
            "local_path": relative_path,
            "crawl_timestamp": datetime.now().isoformat(
                timespec="seconds"
            ),
            "etag": result.get("etag") or "",
            "last_modified": result.get("last_modified") or "",
        }

        added = add_document(record)

        if not added:
            destination.unlink(missing_ok=True)
            return "duplicate"

        return "downloaded"
