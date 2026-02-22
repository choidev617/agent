from __future__ import annotations

import polars as pl

SPENDING_COLS = [
    "BILLING_PROVIDER_NPI_NUM",
    "SERVICING_PROVIDER_NPI_NUM",
    "HCPCS_CODE",
    "CLAIM_FROM_MONTH",
    "TOTAL_UNIQUE_BENEFICIARIES",
    "TOTAL_CLAIMS",
    "TOTAL_PAID",
]

NPPES_COLS = [
    "NPI",
    "Entity Type Code",
    "Provider Organization Name (Legal Business Name)",
    "Provider Last Name (Legal Name)",
    "Provider First Name",
    "Provider Business Practice Location Address State Name",
    "Provider Business Practice Location Address Postal Code",
    "Healthcare Provider Taxonomy Code_1",
    "Provider Enumeration Date",
    "Authorized Official Last Name",
    "Authorized Official First Name",
]

LEIE_COLS = ["NPI", "LASTNAME", "FIRSTNAME", "STATE", "EXCLTYPE", "EXCLDATE", "REINDATE"]


def load_spending(path: str) -> pl.DataFrame:
    return (
        pl.scan_parquet(path)
        .select(SPENDING_COLS)
        .with_columns(
            pl.col("CLAIM_FROM_MONTH").cast(pl.Date),
            pl.col("TOTAL_UNIQUE_BENEFICIARIES").cast(pl.Int64),
            pl.col("TOTAL_CLAIMS").cast(pl.Int64),
            pl.col("TOTAL_PAID").cast(pl.Float64),
        )
        .collect(streaming=True)
    )


def load_leie(path: str) -> pl.DataFrame:
    return (
        pl.scan_csv(path, infer_schema_length=1000, ignore_errors=True)
        .select(LEIE_COLS)
        .with_columns(
            pl.col("NPI").cast(pl.Utf8).str.strip_chars(),
            pl.col("EXCLDATE").cast(pl.Utf8),
            pl.col("REINDATE").cast(pl.Utf8),
            pl.col("LASTNAME").cast(pl.Utf8).str.to_uppercase(),
            pl.col("FIRSTNAME").cast(pl.Utf8).str.to_uppercase(),
            pl.col("STATE").cast(pl.Utf8).str.to_uppercase(),
        )
        .collect(streaming=True)
    )


def load_nppes(path: str) -> pl.DataFrame:
    return (
        pl.scan_csv(path, infer_schema_length=2000, ignore_errors=True)
        .select(NPPES_COLS)
        .with_columns(
            pl.col("NPI").cast(pl.Utf8).str.strip_chars(),
            pl.col("Entity Type Code").cast(pl.Utf8),
            pl.col("Provider Enumeration Date").cast(pl.Utf8),
            pl.col("Provider Last Name (Legal Name)").cast(pl.Utf8).str.to_uppercase(),
            pl.col("Provider First Name").cast(pl.Utf8).str.to_uppercase(),
            pl.col("Provider Business Practice Location Address State Name").cast(pl.Utf8).str.to_uppercase(),
            pl.col("Authorized Official Last Name").cast(pl.Utf8).str.to_uppercase(),
            pl.col("Authorized Official First Name").cast(pl.Utf8).str.to_uppercase(),
        )
        .collect(streaming=True)
    )
