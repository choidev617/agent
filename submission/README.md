# Medicaid Fraud Signal Detection Engine (Competition Submission)

CPU-first implementation using Polars.

## Quickstart

```bash
./setup.sh
./run.sh --sample
```

Produces `fraud_signals.json`.

## Full-data run

```bash
./run.sh \
  --medicaid /path/medicaid-provider-spending.parquet \
  --leie /path/UPDATED.csv \
  --nppes /path/nppes.csv \
  --output fraud_signals.json
```

## Notes
- Designed for lazy/streaming reads where practical.
- No huge dataset download in setup by default.
- Includes tests for all 6 required signals.
