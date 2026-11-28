
import time
from pathlib import Path

from core.utils import calculate_sha256


class Downloader:

    def __init__(self, session, delay_seconds=2, timeout=120):
        self.session = session
        self.delay_seconds = delay_seconds
        self.timeout = timeout
        self.last_request_time = 0

    def wait(self):
        elapsed = time.time() - self.last_request_time

        if elapsed < self.delay_seconds:
            time.sleep(self.delay_seconds - elapsed)

    def download(
        self,
        url,
        destination,
        headers=None,
        retries=3,
    ):
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)

        temporary_file = destination.with_name(
            destination.name + ".part"
        )

        for attempt in range(1, retries + 1):

            try:
                self.wait()

                print(f"Downloading: {destination.name}")

                with self.session.get(
                    url,
                    stream=True,
                    headers=headers or {},
                    timeout=self.timeout,
                ) as response:

                    self.last_request_time = time.time()
                    print(f"HTTP status: {response.status_code}")

                    if response.status_code == 304:
                        return {
                            "status": "unchanged",
                            "etag": response.headers.get("ETag"),
                            "last_modified": response.headers.get(
                                "Last-Modified"
                            ),
                        }

                    response.raise_for_status()

                    with temporary_file.open("wb") as file:

                        for chunk in response.iter_content(
                            chunk_size=1024 * 1024
                        ):
                            if chunk:
                                file.write(chunk)

                    etag = response.headers.get("ETag")
                    last_modified = response.headers.get(
                        "Last-Modified"
                    )

                result = {
                    "status": "downloaded",
                    "size": temporary_file.stat().st_size,
                    "sha256": calculate_sha256(temporary_file),
                    "etag": etag,
                    "last_modified": last_modified,
                    "temporary_file": temporary_file,
                }

                return result

            except Exception as error:

                temporary_file.unlink(missing_ok=True)

                print(
                    f"  Attempt {attempt}/{retries} failed: {error}"
                )

                if attempt < retries:
                    time.sleep(2 ** attempt)

        raise RuntimeError(
            f"Download failed after {retries} attempts: {url}"
        )
