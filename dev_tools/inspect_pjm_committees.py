
import requests
import time
from bs4 import BeautifulSoup

URL = "https://www.pjm.com/committees-and-groups/committees/mrc"

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (compatible; DocumentCollector/1.0)"
})

for attempt in range(1, 4):
    try:
        print(f"Attempt {attempt}/3...")
        response = session.get(URL, timeout=90)
        print("HTTP:", response.status_code)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        container = soup.find(id="meeting-materials-container")

        if container:
            print("Committee ID:", container.get("data-committee-id"))
            print("Container attributes:", container.attrs)
        else:
            print("Container not found.")
            for element in soup.find_all(attrs={"data-committee-id": True}):
                print("Found:", element.attrs)

        break

    except requests.RequestException as error:
        print("ERROR:", error)
        if attempt < 3:
            print("Retrying in 5 seconds...")
            time.sleep(5)
