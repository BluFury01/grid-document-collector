
import hashlib
import re
from pathlib import Path


WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def calculate_sha256(file_path):
    """Calculate SHA-256 without loading the entire file into memory."""
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def safe_filename(filename):
    """Sanitise filenames for safe use on Windows."""

    filename = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", filename)
    filename = filename.strip(" .")

    if not filename:
        return "unnamed_file"

    # Windows reserves certain device names, even with extensions.
    name_without_extension = filename.split(".", 1)[0].upper()

    if name_without_extension in WINDOWS_RESERVED_NAMES:
        filename = f"_{filename}"

    return filename


def file_extension(filename):
    return Path(filename).suffix.lower().lstrip(".")
