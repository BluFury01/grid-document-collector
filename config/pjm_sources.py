
PJM_BASE_URL = "https://www.pjm.com"

PJM_SOURCES = [
    {
        "committee": "TEAC",
        "committee_id": "{B9C8A4A2-1A71-491C-B59D-0C27E50E5D41}",
        "container_id": "teac",
        "container_path": "Committees and Groups/TEAC",
        "page_url": f"{PJM_BASE_URL}/committees-and-groups/committees/teac",
    },
    {
        "committee": "MRC",
        "committee_id": "{E5D6D25E-7B9D-4D90-A67F-5A4109D7E9CC}",
        "container_id": "mrc",
        "container_path": "Committees and Groups/MRC",
        "page_url": f"{PJM_BASE_URL}/committees-and-groups/committees/mrc",
    },
]

PJM_MATERIALS_ENDPOINT = (
    f"{PJM_BASE_URL}/m/CommitteesAndGroups/RefreshMaterials"
)

PJM_COLLECTION_YEAR = "2025"
PJM_REQUEST_DELAY_SECONDS = 2
PJM_REQUEST_TIMEOUT_SECONDS = 90
