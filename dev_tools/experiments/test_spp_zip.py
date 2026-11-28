
import requests
import zipfile
import io
from datetime import datetime
from email.utils import parsedate_to_datetime

URL = (
    "https://www.spp.org/Documents/77127/"
    "DPA-2025-November-2233 (Short-Term Reliability Project).zip"
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; DocumentResearch/1.0)"
}

print("Downloading ZIP into memory for inspection...")

response = requests.get(URL, headers=HEADERS, timeout=120)
print(f"HTTP status: {response.status_code}")
response.raise_for_status()

print(f"Downloaded size: {len(response.content):,} bytes")
print(f"Content-Type: {response.headers.get('Content-Type')}")
print(f"Last-Modified: {response.headers.get('Last-Modified')}")

with zipfile.ZipFile(io.BytesIO(response.content)) as archive:

    members = archive.infolist()

    print(f"\nZIP members found: {len(members)}")

    for member in members:
        print(f"\nName: {member.filename}")
        print(f"Size: {member.file_size:,} bytes")
        print(f"Compressed: {member.compress_size:,} bytes")
        print(f"Directory: {member.is_dir()}")

        if member.date_time:
            print(f"ZIP timestamp: {member.date_time}")
