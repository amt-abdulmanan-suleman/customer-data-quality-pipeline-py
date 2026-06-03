# ShopStream Customer Data Quality Pipeline

This project is a local data engineering lab that builds a "golden customer"
dataset from messy customer data exports. It ingests three raw source formats,
standardizes customer fields, deduplicates records, runs data quality checks,
generates an EDA image, and exports curated outputs.

The current implementation is fully local. It does not call a real CRM API.
The CRM input is the local JSON file in `data/raw/crm_export.json`.

## What The Pipeline Does

The main entry point is `pipeline.py`.

Pipeline stages:

1. Ingest raw source files from `data/raw/`.
2. Align all sources to a shared customer schema.
3. Clean and standardize emails, names, phone numbers, regions, and dates.
4. Deduplicate valid-email records using source priority.
5. Preserve invalid-email records without deduplicating them by email.
6. Run configurable data quality checks.
7. Generate a six-panel EDA visualization.
8. Export Parquet, CSV, and quality-report outputs to `data/processed/`.

## Project Structure

```text
.
|-- config.py
|-- generate_data.py
|-- injest.py
|-- clean.py
|-- deduplication.py
|-- validate.py
|-- visualization.py
|-- pipeline.py
|-- tests/
|   |-- test_deduplication.py
|   `-- test_validate.py
|-- data/
|   |-- raw/
|   |   |-- website_customers.csv
|   |   |-- crm_export.json
|   |   `-- erp_customers.txt
|   `-- processed/
|       |-- golden_customers.parquet
|       |-- golden_customers.csv
|       |-- quality_report.csv
|       `-- customer_quality_report.png
`-- logs/
    `-- pipeline.log
```

Note: the ingestion module is currently named `injest.py`. The pipeline imports
that filename directly, so rename it only if you also update imports.

## Inputs

The raw inputs are generated synthetic customer data with intentional quality
issues.

| Source | File | Format | Current Record Count |
| --- | --- | --- | --- |
| Website registrations | `data/raw/website_customers.csv` | CSV, ISO-8859-1 | 1,020 before test-account removal |
| CRM export | `data/raw/crm_export.json` | JSON object with `customers` array | 500 |
| Legacy ERP | `data/raw/erp_customers.txt` | Fixed-width text | 250 |

Website test accounts matching `@test.shopstream.com` are removed during
ingestion. In the latest verified run, this removed 20 website records, leaving
1,750 combined records before cleaning and deduplication.

## Outputs

The pipeline writes these outputs:

| Output | Path | Purpose |
| --- | --- | --- |
| Golden customer Parquet | `data/processed/golden_customers.parquet` | Compressed curated dataset for analytics |
| Golden customer CSV | `data/processed/golden_customers.csv` | Excel-friendly CSV with UTF-8 BOM |
| Quality report CSV | `data/processed/quality_report.csv` | Check-level pass/fail metrics |
| EDA image | `data/processed/customer_quality_report.png` | Six-panel data quality visualization |
| Log file | `logs/pipeline.log` | Timestamped pipeline execution log |

Latest verified output shape:

```text
Input records:          1,750
Output records:           730
Duplicates removed:     1,020
Quality checks passed:  6/7
```

The latest verified Parquet schema includes:

```text
first_name                      str
last_name                       str
phone                           str
region                          str
registration_date    datetime64[us]
opt_out                        bool
source                          str
email_raw                       str
email_valid                    bool
source_priority               int64
email                           str
sources                         str
source_count                float64
```

## Setup

This project was verified with:

```text
Python 3.13.5
pandas 3.0.3
numpy 2.4.6
pyarrow 24.0.0
matplotlib 3.10.9
seaborn 0.13.2
```

There is currently no `requirements.txt` in the workspace. To recreate the
environment manually, create a virtual environment and install the runtime
packages:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install pandas numpy pyarrow matplotlib seaborn
```

If you add a `requirements.txt` later, prefer installing from that file so
dependency versions are reproducible.

## Running The Pipeline

From the project root:

```powershell
.\.venv\Scripts\python.exe pipeline.py
```

Expected high-level behavior:

1. Read files from `data/raw/`.
2. Log each pipeline stage to the console and `logs/pipeline.log`.
3. Write refreshed files under `data/processed/`.
4. Finish with `PIPELINE COMPLETE` if export succeeds.

The current pipeline does not fail when a quality check fails. Quality failures
are written to `quality_report.csv` and logged.

## Regenerating Synthetic Raw Data

The `generate_data.py` script creates the raw source files:

```powershell
.\.venv\Scripts\python.exe generate_data.py
```

Important details:

- The random seed comes from `CONFIG["SEED"]` in `config.py`.
- Running this script overwrites the current raw source files.
- The script currently calls `generate_synthetic_data()` at import/runtime.
- The data intentionally contains duplicates, invalid emails, inconsistent
  regions, inconsistent phone formatting, missing values, and test accounts.

## Running Tests

Run the current regression tests with:

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_deduplication tests.test_validate
```

Current test coverage focuses on:

- Deduplication preserving valid email keys after grouping.
- Deduplication normalizing `opt_out` values to booleans for Parquet export.
- Validation log messages remaining ASCII-safe on Windows consoles.

## Data Cleaning Rules

Implemented in `clean.py`.

Email cleaning:

- Strips surrounding whitespace.
- Lowercases email values.
- Removes internal whitespace.
- Converts empty-like string values to null.
- Validates against `CONFIG["email_regex"]`.

Phone cleaning:

- Removes formatting characters.
- Preserves a leading `+` when present.
- Converts values with fewer than 7 digits to null.

Name cleaning:

- Strips whitespace.
- Collapses repeated whitespace.
- Converts to title case.
- Converts empty-like values to null.

Region cleaning:

- Maps known variants to `US`, `EU`, or `APAC`.
- Converts unmapped values to null.
- Valid target regions are configured in `CONFIG["valid_regions"]`.

## Deduplication Rules

Implemented in `deduplication.py`.

Valid-email records are deduplicated by standardized email. Source priority is
configured in `CONFIG["source_priority"]`:

```python
{"crm": 1, "website": 2, "erp": 3, "marketing": 4}
```

Lower numbers are preferred. For each duplicate email group:

- Start with the highest-priority source record.
- Fill missing phone, region, first name, last name, and registration date from
  lower-priority records if needed.
- Set `opt_out` to true if any source record for that customer opted out.
- Track source provenance in `sources` and `source_count`.

Invalid-email records are appended after deduplication because they cannot be
reliably grouped by email.

## Quality Checks

Implemented in `validate.py`.

The default threshold is `CONFIG["quality_threshold"]`, currently `0.95`.

Checks:

| Check | Rule |
| --- | --- |
| `NOT NULL: email` | Every customer should have an email address |
| `NOT NULL: first_name` | Every customer should have a first name |
| `NOT NULL: region` | Every customer should have a campaign region |
| `UNIQUE: email` | Non-null emails should be unique after dedupe |
| `REGEX: email` | Non-null emails should match the configured email regex |
| `VALUES IN SET: region` | Non-null regions must be `US`, `EU`, or `APAC` |
| `DATE RANGE: registration_date` | Dates must be between `2010-01-01` and the run date |

Latest verified quality result:

```text
PASS  NOT NULL: email              99.86%
PASS  NOT NULL: first_name        100.00%
FAIL  NOT NULL: region             94.79%
PASS  UNIQUE: email                99.86%
PASS  REGEX: email                 99.59%
PASS  VALUES IN SET: region       100.00%
PASS  DATE RANGE: registration_date 100.00%
```

The remaining known quality issue is region completeness. In the latest run,
38 of 730 golden records have null `region`, which is below the 95% threshold.

## Visualization

Implemented in `visualization.py`.

The generated image contains:

1. Customers by region.
2. Monthly registration trend.
3. Records by source system.
4. Field completeness rate.
5. Email validity breakdown.
6. Opt-out rate by region.

The image is written to:

```text
data/processed/customer_quality_report.png
```

## Configuration

Configuration lives in `config.py`.

Important settings:

| Setting | Current Value | Purpose |
| --- | --- | --- |
| `input_dir` | `data/raw` | Raw source directory |
| `output_dir` | `data/processed` | Export directory |
| `valid_regions` | `["US", "EU", "APAC"]` | Accepted region values |
| `email_regex` | configured regex string | Email format validation |
| `quality_threshold` | `0.95` | Pass/fail threshold |
| `source_priority` | CRM, website, ERP, marketing | Deduplication source ranking |
| `SEED` | `42` | Synthetic data generation seed |

`crm_api_url` and `crm_api_key` are placeholder values in this lab. They are
not used by the current pipeline. Do not treat them as production secrets or
real endpoints.

## Troubleshooting

`ModuleNotFoundError: No module named 'pandas'`

Use the project virtual environment:

```powershell
.\.venv\Scripts\python.exe pipeline.py
```

or install dependencies into the Python environment you are using.

`pyarrow.lib.ArrowInvalid` during Parquet export

This usually means a column has mixed Python object types that PyArrow cannot
convert safely. The known `opt_out` boolean/int issue is covered by
`tests/test_deduplication.py`.

Windows console `UnicodeEncodeError`

Validation logs are now ASCII-safe. If this returns in another module, replace
non-ASCII console symbols or configure logging streams with UTF-8 explicitly.

Quality report says `SOME CHECKS FAILED`

That means the pipeline ran, but one or more quality checks missed the
configured threshold. Inspect:

```text
data/processed/quality_report.csv
```

## Known Limitations

- The pipeline uses local files only; no real CRM API integration is currently
  implemented.
- `generate_data.py` overwrites raw data when run.
- There is no pinned dependency file yet.
- Region inference is referenced as optional in `pipeline.py`, but no
  `infer_region_with_llm` implementation is currently wired in.
- `export.py` is not present in the workspace; exports are implemented directly
  in `pipeline.py`.
