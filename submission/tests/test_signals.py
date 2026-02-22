import sys
from pathlib import Path
from datetime import date
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.signals import (
    signal1_excluded_provider,
    signal2_billing_outlier,
    signal3_rapid_escalation,
    signal4_workforce_impossible,
    signal5_shared_official,
    signal6_geographic_implausibility,
)


def _base_spending():
    return pl.DataFrame(
        {
            "BILLING_PROVIDER_NPI_NUM": ["111", "111", "222", "333", "444", "555", "666", "777", "888", "999", "101", "102", "103", "104", "105"],
            "SERVICING_PROVIDER_NPI_NUM": ["111", "111", "222", "333", "444", "555", "666", "777", "888", "999", "101", "102", "103", "104", "105"],
            "HCPCS_CODE": ["G0151", "G0151", "X", "X", "X", "X", "X", "X", "X", "X", "X", "X", "X", "X", "X"],
            "CLAIM_FROM_MONTH": [
                date(2024, 1, 1), date(2024, 2, 1), date(2024, 1, 1), date(2024, 1, 1), date(2024, 1, 1),
                date(2024, 1, 1), date(2024, 1, 1), date(2024, 1, 1), date(2024, 1, 1), date(2024, 1, 1),
                date(2024, 1, 1), date(2024, 1, 1), date(2024, 1, 1), date(2024, 1, 1), date(2024, 1, 1),
            ],
            "TOTAL_UNIQUE_BENEFICIARIES": [5, 5, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10],
            "TOTAL_CLAIMS": [120, 120, 1100, 30, 30, 30, 30, 30, 30, 30, 10, 10, 10, 10, 10],
            "TOTAL_PAID": [1000.0, 8000.0, 2_000_000.0, 100.0, 100.0, 100.0, 100.0, 100.0, 100.0, 100.0, 300_000.0, 300_000.0, 300_000.0, 300_000.0, 300_000.0],
        }
    )


def _nppes():
    return pl.DataFrame(
        {
            "NPI": ["111", "222", "333", "444", "555", "666", "777", "888", "999", "101", "102", "103", "104", "105"],
            "Entity Type Code": ["1", "2", "1", "1", "1", "1", "1", "1", "1", "1", "1", "1", "1", "1"],
            "Provider Organization Name (Legal Business Name)": ["", "ORG222", "", "", "", "", "", "", "", "", "", "", "", ""],
            "Provider Last Name (Legal Name)": ["A"] * 14,
            "Provider First Name": ["B"] * 14,
            "Provider Business Practice Location Address State Name": ["CA"] * 14,
            "Provider Business Practice Location Address Postal Code": ["90001"] * 14,
            "Healthcare Provider Taxonomy Code_1": ["TX"] * 14,
            "Provider Enumeration Date": ["2023-01-01"] + ["2020-01-01"] * 13,
            "Authorized Official Last Name": ["OFF"] * 9 + ["SMITH"] * 5,
            "Authorized Official First Name": ["X"] * 9 + ["JOHN"] * 5,
        }
    )


def _leie():
    return pl.DataFrame({"NPI": ["111"], "LASTNAME": ["A"], "FIRSTNAME": ["B"], "STATE": ["CA"], "EXCLTYPE": ["1128"], "EXCLDATE": ["20200101"], "REINDATE": [None]})


def test_signal1_excluded_provider():
    out = signal1_excluded_provider(_base_spending(), _leie())
    assert out.height >= 1


def test_signal2_billing_outlier():
    out = signal2_billing_outlier(_base_spending(), _nppes())
    assert out.filter(pl.col("BILLING_PROVIDER_NPI_NUM") == "222").height >= 1


def test_signal3_rapid_escalation():
    spending = pl.DataFrame({
        "BILLING_PROVIDER_NPI_NUM": ["111", "111", "111", "111"],
        "SERVICING_PROVIDER_NPI_NUM": ["111", "111", "111", "111"],
        "HCPCS_CODE": ["X", "X", "X", "X"],
        "CLAIM_FROM_MONTH": [date(2024, 1, 1), date(2024, 2, 1), date(2024, 3, 1), date(2024, 4, 1)],
        "TOTAL_UNIQUE_BENEFICIARIES": [1, 1, 1, 1],
        "TOTAL_CLAIMS": [10, 10, 10, 10],
        "TOTAL_PAID": [100.0, 500.0, 3000.0, 8000.0],
    })
    out = signal3_rapid_escalation(spending, _nppes())
    assert out.height >= 1


def test_signal4_workforce_impossible():
    out = signal4_workforce_impossible(_base_spending(), _nppes())
    assert out.height >= 1


def test_signal5_shared_official():
    out = signal5_shared_official(_base_spending(), _nppes())
    assert out.height >= 1


def test_signal6_geographic_implausibility():
    out = signal6_geographic_implausibility(_base_spending(), _nppes())
    assert out.height >= 1
