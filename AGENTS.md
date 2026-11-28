# Instructions for AI coding agents

## 1. Project overview and purpose

Grid Document Collector is an independent portfolio project for discovering and collecting publicly accessible electricity-market documents from Southwest Power Pool (SPP) and PJM Interconnection sources. It demonstrates recursive discovery, HTTP downloads, CSV metadata tracking, SHA-256 integrity checks, revision handling, and SPP ZIP extraction. It is a sample collection, not a complete historical archive or a production service.

Use the code and current configuration as the source of truth. Do not infer broader source coverage or completeness from README example counts or evidence exports.

## 2. Architecture and folder structure

- `config/`: SPP and PJM source definitions and request/collection settings.
- `scrapers/`: Source-specific discovery and collection logic (`spp.py`, `pjm.py`).
- `core/`: Shared CSV database, downloader, hashing, and filename utilities.
- `tests/`: Collection verification script; this is not currently a conventional automated unit-test suite.
- `dev_tools/`: Diagnostics, experiments, maintenance, and manual validation scripts. These are development aids, not the supported runtime interface.
- `data/`: Runtime downloads and combined metadata database; generated content is ignored by Git.
- `logs/`, `diagnostics_output/`: Runtime reports and diagnostic artifacts; ignored by Git.
- `evidence/`: Tracked portfolio discovery exports and QA summaries. Do not replace or regenerate these casually; they are supporting evidence, not runtime state.
- `main.py`: Full configured SPP collection entry point.
- `run_spp_sample.py`, `run_pjm_sample.py`: Sample collection entry points.
- `report_spp.py`, `refresh_pjm_discovery.py`: Discovery-only report/export entry points.

The SPP and PJM scrapers share the downloader and metadata database, but their source parsing, revision path conventions, and operational wrappers are separate.

## 3. SPP and PJM scraper responsibilities

### SPP (`scrapers/spp.py`)

- Recursively browses configured SPP document folders and deduplicates discovered documents by URL.
- Applies the configured posting-date cutoff when a posting date can be parsed, and special rules for Tariff Studies.
- Downloads files, compares content with an existing version for a source URL, and stores changed content under a versioned path.
- Retains ZIP archives and extracts eligible members under an `extracted/` directory, recording members as metadata rows linked to their parent ZIP.
- `main.py` invokes the full SPP run. Do not run it without explicit user approval.

### PJM (`scrapers/pjm.py`)

- Loads PJM `robots.txt`, checks URLs against it, reads configured committee pages, validates committee IDs, and posts to the meeting-materials endpoint for the configured year.
- Filters returned links to the configured PJM host and expected materials path; derives filenames and meeting dates from URLs.
- Downloads documents and tracks content changes and HTTP validators. PJM revision filenames use timestamps, unlike SPP's numbered versions.
- `run_pjm_sample.py` discovers and downloads a sample. `refresh_pjm_discovery.py` performs discovery and writes a CSV report. Do not run either against live sources during routine tests.

Source coverage, folder IDs, committee IDs, date cutoffs, and collection year are configuration decisions. Never change them silently; explain the impact and obtain direction when the requested change is ambiguous.

## 4. Shared core modules and responsibilities

- `core/downloader.py`: Throttled streamed HTTP downloads, `.part` temporary files, retries, HTTP status handling, and response validator extraction.
- `core/database.py`: Loads, atomically rewrites, and appends records in `data/database/documents.csv`; defines the 17 metadata fields and updates validators for an existing URL/content version.
- `core/utils.py`: Chunked SHA-256 calculation, Windows-safe filename sanitization, and extension extraction.

The CSV database is a simple local store. Each update reads and rewrites the full file; avoid assuming concurrent writers are safe.

## 5. Environment setup and dependency installation

The README specifies Python 3.10 or later. Dependencies are pinned in `requirements.txt` (Requests, Beautiful Soup, and lxml).

On Windows PowerShell, from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Never commit the virtual environment. Do not install additional dependencies unless the change needs them; update the dependency file deliberately and explain why.

## 6. Commands for running the application, sample collectors and verification

From the repository root:

```powershell
python .\main.py                         # Full SPP collection; explicit approval required
python .\run_spp_sample.py               # Live SPP discovery and sample downloads
python .\run_pjm_sample.py               # Live PJM discovery and sample downloads
python .\report_spp.py                   # Live SPP discovery; writes reports under logs/
python .\refresh_pjm_discovery.py        # Live PJM discovery; writes a report under logs/
python .\tests\verify_collection.py      # Checks the existing local CSV and files
python -m compileall .\config .\core .\scrapers .\tests .\main.py .\run_spp_sample.py .\run_pjm_sample.py
```

The discovery and sample commands make live source requests; they are not routine test commands. The verification script requires an existing local metadata database and downloaded files. It is a data check, not a substitute for automated tests. Use discovery-only reporting only when live access is explicitly within the task scope.

## 7. Testing requirements and coding standards

- For code changes, run relevant automated tests and a compile check, and report exact commands and outcomes. If the repository lacks a relevant test, state that and add focused tests where appropriate.
- Routine tests must not make live SPP or PJM requests. Use mocked sessions/responses or saved fixtures. Keep tests deterministic and avoid writes to the real `data/` and `logs/` paths.
- No conventional unit-test framework is currently configured. `tests/verify_collection.py` checks existing downloaded records; it does not exercise scraper behavior.
- Follow the existing Python style: focused functions, standard-library modules where practical, explicit timeouts, and source-specific behavior kept in the scraper that owns it. Prefer shared helpers when behavior truly is common.
- Preserve current behavior when refactoring. Add or update tests for intentional behavior changes, especially discovery parsing, metadata, HTTP validators, revisions, and archive handling.
- Explain changes, test results, material risks, and behavior that could not be tested. Do not claim production readiness without evidence.

## 8. Data integrity, downloading, hashing, revision and ZIP extraction safeguards

- Keep streaming downloads and temporary-file replacement; do not write partial response bodies directly to final document paths.
- Use SHA-256 to verify content and compare revisions. Do not treat filename or URL equality alone as proof that bytes are unchanged.
- Preserve the metadata schema and its relationships: extracted SPP members use a member-specific source URL and record their `parent_zip`.
- Preserve HTTP ETag and Last-Modified conditional request behavior where supplied.
- Keep ZIP extraction bounded by configured file-count and uncompressed-size limits. Continue rejecting traversal paths and symbolic links, sanitizing member path components, and enforcing actual streamed sizes as well as archive-declared sizes.
- Do not weaken size limits, remove hash checks, change duplicate/revision semantics, or alter where files are stored without explaining the data-integrity impact.
- Be aware that file movement and CSV metadata writes are not one transaction and that extraction may partially complete before an error. Changes should make recovery/reporting clearer rather than silently hiding partial work.

## 9. Git and repository rules

- Never commit downloaded documents, generated databases, logs, virtual environments, secrets, or other runtime artifacts. Keep `.gitignore` protections effective.
- Do not commit or push unless explicitly instructed.
- Inspect `git status` and the diff before editing and before finishing. Preserve unrelated user changes; never reset, overwrite, or stage them as part of another task.
- Keep changes scoped and avoid committing generated discovery exports or QA summaries unless explicitly requested.
- Do not silently change collection scope, date filters, source configuration, or evidence claims.

## 10. Security and operational precautions

- Never run full collection jobs without explicit approval. Collection can issue many requests and download substantial amounts of data.
- Never make live requests to SPP or PJM during routine testing. Use mocks or fixtures.
- Treat scraped URLs, filenames, HTML, ZIP member paths, and archive contents as untrusted input. Validate hosts and paths, sanitize local names, and retain archive traversal and resource-limit checks.
- Use request timeouts and throttling. Respect PJM robots.txt checks; do not bypass them. Avoid logging secrets or unnecessary sensitive local paths.
- Do not add credentials to source files or generated reports. Keep secrets out of Git and follow the existing `.gitignore` rules.
- Clearly identify any live, network-dependent, destructive, or large-volume operation before performing it, and do not claim untested behavior was verified.
