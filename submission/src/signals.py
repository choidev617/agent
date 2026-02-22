from __future__ import annotations

from datetime import date
import polars as pl

HOME_HEALTH_CODES = {*(f"G0{i}" for i in range(151, 163)), "G0299", "G0300", "S9122", "S9123", "S9124", "T1019", "T1020", "T1021", "T1022"}


def _yyyymmdd_to_date(expr: pl.Expr) -> pl.Expr:
    return expr.str.strptime(pl.Date, format="%Y%m%d", strict=False)


def signal1_excluded_provider(spending: pl.DataFrame, leie: pl.DataFrame) -> pl.DataFrame:
    s = spending.select(["BILLING_PROVIDER_NPI_NUM", "SERVICING_PROVIDER_NPI_NUM", "CLAIM_FROM_MONTH", "TOTAL_PAID"]).with_columns(
        pl.concat_list(["BILLING_PROVIDER_NPI_NUM", "SERVICING_PROVIDER_NPI_NUM"]).alias("npi_list")
    ).explode("npi_list").rename({"npi_list": "NPI"})
    l = leie.with_columns(
        pl.col("REINDATE").cast(pl.Utf8),
        _yyyymmdd_to_date(pl.col("EXCLDATE").cast(pl.Utf8)).alias("excl_date"),
        _yyyymmdd_to_date(pl.col("REINDATE").cast(pl.Utf8)).alias("rein_date"),
    )
    j = s.join(l, on="NPI", how="inner")
    j = j.filter((pl.col("excl_date") < pl.col("CLAIM_FROM_MONTH")) & (pl.col("rein_date").is_null() | (pl.col("rein_date") > pl.col("CLAIM_FROM_MONTH"))))
    return j.group_by("NPI", "EXCLTYPE", "excl_date").agg(pl.col("TOTAL_PAID").sum().alias("paid_after_exclusion"))


def signal2_billing_outlier(spending: pl.DataFrame, nppes: pl.DataFrame) -> pl.DataFrame:
    totals = spending.group_by("BILLING_PROVIDER_NPI_NUM").agg(pl.col("TOTAL_PAID").sum().alias("provider_total"))
    meta = nppes.select(["NPI", "Healthcare Provider Taxonomy Code_1", "Provider Business Practice Location Address State Name"]).rename({"NPI": "BILLING_PROVIDER_NPI_NUM", "Provider Business Practice Location Address State Name": "state", "Healthcare Provider Taxonomy Code_1": "taxonomy"})
    m = totals.join(meta, on="BILLING_PROVIDER_NPI_NUM", how="left")
    grp = m.group_by("taxonomy", "state").agg(
        pl.col("provider_total").median().alias("peer_median"),
        pl.col("provider_total").quantile(0.99).alias("peer_p99"),
    )
    out = m.join(grp, on=["taxonomy", "state"], how="left").with_columns((pl.col("provider_total") / pl.col("peer_median")).alias("ratio"))
    return out.filter(pl.col("provider_total") >= pl.col("peer_p99"))


def signal3_rapid_escalation(spending: pl.DataFrame, nppes: pl.DataFrame) -> pl.DataFrame:
    monthly = spending.group_by("BILLING_PROVIDER_NPI_NUM", "CLAIM_FROM_MONTH").agg(pl.col("TOTAL_PAID").sum().alias("paid_month"))
    first_month = monthly.group_by("BILLING_PROVIDER_NPI_NUM").agg(pl.col("CLAIM_FROM_MONTH").min().alias("first_month"))
    enum = nppes.select(["NPI", "Provider Enumeration Date"]).rename({"NPI": "BILLING_PROVIDER_NPI_NUM"}).with_columns(pl.col("Provider Enumeration Date").str.strptime(pl.Date, "%Y-%m-%d", strict=False).alias("enum_date"))
    base = first_month.join(enum, on="BILLING_PROVIDER_NPI_NUM", how="left")
    candidates = base.filter((pl.col("enum_date").is_not_null()) & ((pl.col("first_month") - pl.col("enum_date")).dt.total_days() <= 730))
    x = monthly.join(candidates.select("BILLING_PROVIDER_NPI_NUM"), on="BILLING_PROVIDER_NPI_NUM", how="inner").sort(["BILLING_PROVIDER_NPI_NUM", "CLAIM_FROM_MONTH"])
    x = x.with_columns((pl.col("paid_month") / pl.col("paid_month").shift(1) - 1).over("BILLING_PROVIDER_NPI_NUM").alias("mom_growth"))
    x = x.with_columns(pl.col("mom_growth").rolling_mean(window_size=3).over("BILLING_PROVIDER_NPI_NUM").alias("growth_3m"))
    return x.group_by("BILLING_PROVIDER_NPI_NUM").agg(pl.col("growth_3m").max().alias("peak_growth_3m")).filter(pl.col("peak_growth_3m") > 2.0)


def signal4_workforce_impossible(spending: pl.DataFrame, nppes: pl.DataFrame) -> pl.DataFrame:
    orgs = nppes.filter(pl.col("Entity Type Code") == "2").select(pl.col("NPI").alias("BILLING_PROVIDER_NPI_NUM"))
    m = spending.join(orgs, on="BILLING_PROVIDER_NPI_NUM", how="inner")
    by_month = m.group_by("BILLING_PROVIDER_NPI_NUM", "CLAIM_FROM_MONTH").agg(pl.col("TOTAL_CLAIMS").sum().alias("claims"), pl.col("TOTAL_PAID").sum().alias("paid"))
    out = by_month.with_columns((pl.col("claims") / 22 / 8).alias("claims_per_hour")).filter(pl.col("claims_per_hour") > 6)
    return out


def signal5_shared_official(spending: pl.DataFrame, nppes: pl.DataFrame) -> pl.DataFrame:
    paid = spending.group_by("BILLING_PROVIDER_NPI_NUM").agg(pl.col("TOTAL_PAID").sum().alias("provider_total"))
    officials = nppes.select(["NPI", "Authorized Official Last Name", "Authorized Official First Name"]).rename({"NPI": "BILLING_PROVIDER_NPI_NUM", "Authorized Official Last Name": "last", "Authorized Official First Name": "first"})
    m = officials.join(paid, on="BILLING_PROVIDER_NPI_NUM", how="left").with_columns(pl.col("provider_total").fill_null(0.0))
    grp = m.group_by("last", "first").agg(pl.col("BILLING_PROVIDER_NPI_NUM").n_unique().alias("npi_count"), pl.col("provider_total").sum().alias("combined_total"))
    return grp.filter((pl.col("npi_count") >= 5) & (pl.col("combined_total") > 1_000_000))


def signal6_geographic_implausibility(spending: pl.DataFrame, nppes: pl.DataFrame) -> pl.DataFrame:
    home = spending.filter(pl.col("HCPCS_CODE").is_in(list(HOME_HEALTH_CODES)))
    m = home.join(nppes.select([pl.col("NPI").alias("BILLING_PROVIDER_NPI_NUM"), pl.col("Provider Business Practice Location Address State Name").alias("state")]), on="BILLING_PROVIDER_NPI_NUM", how="left")
    g = m.group_by("BILLING_PROVIDER_NPI_NUM", "state", "CLAIM_FROM_MONTH").agg(
        pl.col("TOTAL_CLAIMS").sum().alias("claims"),
        pl.col("TOTAL_UNIQUE_BENEFICIARIES").sum().alias("beneficiaries"),
    )
    g = g.with_columns((pl.col("beneficiaries") / pl.col("claims")).alias("ratio"))
    return g.filter((pl.col("claims") > 100) & (pl.col("ratio") < 0.1))
