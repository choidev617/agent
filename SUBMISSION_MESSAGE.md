# Medicaid Fraud Signal Detection Engine — Competition Entry

This submission provides a CPU-first Python CLI for detecting provider-level Medicaid fraud signals from HHS spending data, OIG LEIE exclusions, and NPPES registry data.

## What’s included
- End-to-end CLI pipeline (`run.sh`) and setup (`setup.sh`)
- Six implemented fraud signal detectors in `src/signals.py`
- Structured JSON report generation in `src/output.py`
- Synthetic tests for all six signals (`tests/test_signals.py`, 6 passing)
- Sample output file (`fraud_signals.json`)

## Design notes
- Polars-based implementation focused on memory-efficient processing
- Streaming/lazy ingestion patterns where practical
- CPU-first path for macOS + Linux; no proprietary infra required
- Clear project structure aligned with competition deliverable format

## How to run
```bash
cd submission
./setup.sh
./run.sh --sample
# or full data
./run.sh --medicaid /path/medicaid-provider-spending.parquet --leie /path/UPDATED.csv --nppes /path/nppes.csv --output fraud_signals.json
```

## Repository snapshot
- Commit: c35b59c
- Bundle: submission.zip
