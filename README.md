
# Grid Document Collector

Automated discovery, collection and validation of public electricity-market documents published by the Southwest Power Pool (SPP) and PJM Interconnection.

This Python portfolio project demonstrates web scraping, recursive document discovery, automated downloads, metadata management, content hashing, revision handling and archive extraction.

## Project Overview

The collector retrieves publicly accessible documents from configured SPP folders and PJM committee sources.

Key capabilities:

- Recursive discovery of SPP folders and subfolders.
- Historical PJM committee material discovery through its meeting-materials endpoint.
- Automated document downloads.
- SHA-256 content hashing and file integrity validation.
- Structured metadata storage in a combined CSV database.
- Duplicate detection using source URLs and content hashes.
- HTTP ETag and Last-Modified tracking where supplied.
- Version-aware storage when document content changes.
- ZIP archive retention and safe member extraction.
- Discovery reports and collection validation.

## Demonstration Results

The project was tested against configured public document sources.

### Discovery

| Source | Scope | Documents discovered |
|---|---|---:|
| SPP | 50 configured source folders | 1,484 |
| PJM | TEAC and MRC, 2025 materials | 844 |
| **Total** | | **2,328** |

All discovered URLs were unique within their respective discovery results.

### Collection and validation

| Metric | Result |
|---|---:|
| SPP metadata records | 579 |
| PJM metadata records | 20 |
| Combined metadata records | 599 |
| Metadata fields | 17 |
| Missing files | 0 |
| File size mismatches | 0 |
| SHA-256 mismatches | 0 |
| Validation failures | 0 |

The 599 records include source documents and extracted ZIP members. They do not represent 599 independent original downloads.

The collection represents a sample and accumulated test collection, not a complete download of all 2,328 discovered documents.

## Source Coverage

### Southwest Power Pool (SPP)

- 50 configured source folders.
- Recursive folder and subfolder discovery.
- 1,484 eligible documents discovered.
- Special handling for Tariff Studies source folders.
- Historical document filtering from 1 January 2025.
- ZIP archive retention and member extraction.
- Version-aware storage for changed documents.

### PJM Interconnection

- Transmission Expansion Advisory Committee (TEAC).
- Members Committee (MRC).
- 2025 historical meeting materials.
- 844 unique documents discovered.
- Discovery through PJM's meeting-materials endpoint.
- Robots.txt checks and request throttling.
- Sample collection across available document formats and meeting dates.

## Technology

- Python
- Requests
- BeautifulSoup
- lxml
- CSV
- SHA-256
- ZIP file handling
- HTTP conditional requests

## Project Structure

```text
grid-document-collector/
├── config/
│   ├── settings.py
│   ├── spp_sources.py
│   └── pjm_sources.py
├── core/
│   ├── database.py
│   ├── downloader.py
│   └── utils.py
├── scrapers/
│   ├── spp.py
│   └── pjm.py
├── tests/
│   └── verify_collection.py
├── evidence/
│   ├── pjm_discovery_20261128_153136.csv
│   ├── spp_discovery_20261127_055818.csv
│   ├── spp_summary_20261127_055818.txt
│   └── portfolio_qa_summary.txt
├── dev_tools/
│   ├── experiments/
│   ├── maintenance/
│   └── validation/
├── main.py
├── report_spp.py
├── refresh_pjm_discovery.py
├── run_spp_sample.py
├── run_pjm_sample.py
├── requirements.txt
├── README.md
└── .gitignore
```

The `dev_tools` directory contains development, diagnostic and experimental scripts used during implementation. These are retained for reference and are not part of the supported execution workflow.

## Installation

Requirements: Python 3.10 or later.

Clone the repository:

```powershell
git clone <your-repository-url>
cd grid-document-collector
```

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

## Running the Project

### SPP sample collection

Discovers current eligible SPP documents and selects a representative sample of up to 25 documents.

```powershell
python .\run_spp_sample.py
```

### PJM sample collection

Discovers TEAC and MRC materials and selects up to 10 documents per committee.

```powershell
python .\run_pjm_sample.py
```

### SPP discovery report

Runs discovery without downloading documents and generates CSV and text reports.

```powershell
python .\report_spp.py
```

### PJM discovery refresh

Runs PJM discovery without downloading documents.

```powershell
python .\refresh_pjm_discovery.py
```

### Full SPP collection

The main entry point runs the full configured SPP collection.

```powershell
python .\main.py
```

**Note:** A full collection can download a substantial volume of data. Use the sample runner first.

## Data and Metadata

Collected files and the CSV database are generated locally.

Typical runtime directories:

```text
data/
├── downloads/
│   ├── SPP/
│   └── PJM/
└── database/
    └── documents.csv

logs/
```

These generated files are excluded from Git because document collections can be large. A fresh installation creates its own local data and log directories as needed.

The combined metadata database contains 17 fields:

- `source_iso`
- `source_key`
- `source_url`
- `file_name`
- `file_extension`
- `file_size_bytes`
- `content_sha256`
- `title`
- `posting_date`
- `container_id`
- `container_path`
- `meeting_date`
- `parent_zip`
- `local_path`
- `crawl_timestamp`
- `etag`
- `last_modified`

## Validation

The verification script checks downloaded files against their recorded metadata.

It validates:

- File existence.
- Recorded versus actual file size.
- SHA-256 content hashes.

Run after collecting documents:

```powershell
python .\tests\verify_collection.py
```

The recorded portfolio validation result was:

```text
Records checked:       599
Passed:                599
Failed:                0
Missing files:         0
File size mismatches:  0
SHA-256 mismatches:    0
```

A fresh clone will not contain the original downloaded files or database, so run a collection before running the verification script.

## Scope and Limitations

- This is an independent portfolio demonstration using publicly accessible SPP and PJM materials.
- Discovery results reflect the configured source scope at the time of collection.
- Downloads represent a sample and accumulated collection, not a complete historical backfill.
- Website structures and endpoints can change, requiring scraper maintenance.
- Server-provided HTTP validators are not available for every document.
- The development tools are retained for reference and are not guaranteed to be supported as standalone commands.

## Portfolio Evidence

The `evidence` directory contains discovery exports and a quality-assurance summary supporting the reported results.

The project demonstrates an end-to-end document collection workflow, from source discovery through download, metadata registration, revision handling and integrity validation.
