
import requests

URLS = {
    "SPP": "https://www.spp.org/spp-documents-filings/?id=18367",
    "PJM_MRC": "https://www.pjm.com/committees-and-groups/committees/mrc",
    "PJM_TEAC": "https://www.pjm.com/committees-and-groups/committees/teac",
}

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 Chrome/130.0 Safari/537.36"
}

session = requests.Session()
session.headers.update(headers)

for name, url in URLS.items():
    print("\n" + "=" * 60)
    print(f"TESTING: {name}")
    print("=" * 60)

    try:
        response = session.get(url, timeout=30)

        print(f"HTTP Status: {response.status_code}")
        print(f"Final URL: {response.url}")
        print(f"Content Type: {response.headers.get('Content-Type')}")
        print(f"Response Size: {len(response.content):,} bytes")

        if response.ok:
            print(f"HTML Title: {response.text[:500]}")
            print("Request successful.")
        else:
            print(f"Response: {response.text[:300]}")

    except requests.RequestException as error:
        print(f"ERROR: {error}")
