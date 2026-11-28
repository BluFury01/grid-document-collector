
import requests

URL = "https://www.pjm.com/Scripts/MVC/Custom/PJM.Website.Feature.MeetingMaterials.js"

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (compatible; DocumentCollector/1.0)"
})

response = session.get(URL, timeout=60)
response.raise_for_status()

lines = response.text.splitlines()

print("=" * 70)
print("PJM MEETING MATERIALS FILTER LOGIC")
print("=" * 70)

for start, end in [(35, 105)]:
    for number in range(start, min(end, len(lines))):
        print(f"{number + 1}: {lines[number]}")
