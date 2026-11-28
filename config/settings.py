
from datetime import date

# SPP settings
SPP_BASE_URL = "https://www.spp.org"

# Collection cutoff
SINCE_DATE = date(2025, 1, 1)

# Request controls
REQUEST_DELAY_SECONDS = 2
REQUEST_TIMEOUT_SECONDS = 60

# ZIP extraction safety limits
ZIP_MAX_FILES = 10000
ZIP_MAX_MEMBER_SIZE_BYTES = 1024 * 1024 * 1024  # 1 GB
ZIP_MAX_TOTAL_SIZE_BYTES = 5 * 1024 * 1024 * 1024  # 5 GB