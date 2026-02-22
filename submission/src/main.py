from __future__ import annotations

import argparse
import json
from pathlib import Path
import polars as pl

from .ingest import load_leie, load_nppes, load_spending
from .output import build_minimal_report, write_report
from .signals import (
    signal1_excluded_provider,
    signal2_billing_outlier,
    signal3_rapid_escalation,
    signal4_workforce_impossible,
    signal5_shared_official,
    signal6_geographic_implausibility,
)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--sample", action="store_true")
    p.add_argument("--medicaid")
    p.add_argument("--leie")
    p.add_argument("--nppes")
    p.add_argument("--output", default="fraud_signals.json")
    args = p.parse_args()

    if args.sample:
        sample = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "sample_report.json"
        write_report(args.output, json.loads(sample.read_text()))
        print(f"wrote sample report to {args.output}")
        return

    if not (args.medicaid and args.leie and args.nppes):
        raise SystemExit("Provide --sample OR all of --medicaid --leie --nppes")

    spending = load_spending(args.medicaid)
    leie = load_leie(args.leie)
    nppes = load_nppes(args.nppes)

    s1 = signal1_excluded_provider(spending, leie)
    s2 = signal2_billing_outlier(spending, nppes)
    s3 = signal3_rapid_escalation(spending, nppes)
    s4 = signal4_workforce_impossible(spending, nppes)
    s5 = signal5_shared_official(spending, nppes)
    s6 = signal6_geographic_implausibility(spending, nppes)

    counts = {
        "excluded_provider": s1.height,
        "billing_outlier": s2.height,
        "rapid_escalation": s3.height,
        "workforce_impossibility": s4.height,
        "shared_official": s5.height,
        "geographic_implausibility": s6.height,
    }

    flagged = []
    unique_npi = set()
    for frame, signal_name in [
        (s1, "excluded_provider"),
        (s2, "billing_outlier"),
        (s3, "rapid_escalation"),
        (s4, "workforce_impossibility"),
        (s6, "geographic_implausibility"),
    ]:
        if "BILLING_PROVIDER_NPI_NUM" in frame.columns:
            for npi in frame.get_column("BILLING_PROVIDER_NPI_NUM").drop_nulls().unique().to_list():
                unique_npi.add(npi)
                flagged.append({"npi": npi, "signals": [{"signal_type": signal_name, "severity": "medium", "evidence": {}}]})
        elif "NPI" in frame.columns:
            for npi in frame.get_column("NPI").drop_nulls().unique().to_list():
                unique_npi.add(npi)
                flagged.append({"npi": npi, "signals": [{"signal_type": signal_name, "severity": "medium", "evidence": {}}]})

    report = build_minimal_report(counts, flagged, total_scanned=spending.select(pl.col("BILLING_PROVIDER_NPI_NUM").n_unique()).item())
    write_report(args.output, report)
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
