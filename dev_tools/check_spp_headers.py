
import csv
import requests
from pathlib import Path

csv_path = Path("logs")

reports = sorted(csv_path.glob("spp_discovery_*.csv"))

if not reports:
    raise SystemExit("No SPP discovery report found.")

with reports[-1].open(
    "r", encoding="utf-8-sig", newline=""
) as file:
    document = next(csv.DictReader(file))

url = document["url"]

print("Testing:", url)

response = requests.head(
    url,
    headers={
        "User-Agent": "Mozilla/5.0 (compatible; DocumentCollector/1.0)"
    },
    allow_redirects=True,
    timeout=30,
)

print("\nHTTP STATUS:", response.status_code)

for header in (
    "ETag",
    "Last-Modified",
    "Content-Length",
    "Content-Type",
):
    print(f"{header}: {response.headers.get(header, 'Not provided')}")
