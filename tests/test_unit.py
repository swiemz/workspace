"""Unit tests for code/clean.py (cleaning and merging logic). No network or map libraries needed."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))

import clean  # noqa: E402


# ---------- helpers: tiny versions of the two sources ----------
def lead_rows():
    return pd.DataFrame(
        {
            "census_tract": ["1", "1", "2", "43.02", "44", "Source: Onondaga County Health Department", "Data notes:"],
            "year": [2018, 2019, 2019, 2019, 2019, 2019, 2019],
            "pct_tested_children_ebll_5plus": [0.09, np.nan, 0.1325, 0.0, np.nan, np.nan, np.nan],
            "suppressed": [False, True, False, False, True, False, False],
        }
    )


def readiness_rows():
    return pd.DataFrame(
        {
            "Cnss_Tr": ["1", " 2 ", "43.02", "44.01"],
            "NnPv_NR": [0.5, 0.297297, 0.0, 0.0],
            "NnPvr_R": [0.0, 0.081081, 0.0, 0.0],
            "NnPvrtP": [0.5, 0.378378, 0.0, 0.0],
            "Pvrt_NR": [0.5, 0.459459, 0.0, 1.0],
            "Pvrty_R": [0.0, 0.162162, 0.0, 0.0],
            "PvrtyPr": [0.5, 0.621622, 0.0, 1.0],
            "StdntCn": ["<=20", "21-50", " ", "<=20"],
        }
    )


# ---------- tract key ----------
def test_tract_key_is_stripped_string():
    out = clean.clean_tract_key(pd.Series([" 5.01 ", "17.02"]))
    assert out.tolist() == ["5.01", "17.02"]


def test_tract_key_drops_trailing_dot_zero():
    assert clean.clean_tract_key(pd.Series([44.0])).tolist() == ["44"]


# ---------- lead ----------
def test_lead_keeps_only_requested_year():
    out = clean.clean_lead(lead_rows(), year=2019)
    assert len(out) == 4  # tracts 1, 2, 43.02, 44 in 2019


def test_lead_drops_footer_rows():
    out = clean.clean_lead(lead_rows())
    assert not out["census_tract"].str.contains("Source|notes", case=False).any()


def test_lead_suppressed_becomes_missing_not_zero():
    out = clean.clean_lead(lead_rows()).set_index("census_tract")
    assert pd.isna(out.loc["44", "lead_rate"])
    assert out.loc["44", "lead_suppressed"]


def test_lead_true_zero_is_kept():
    out = clean.clean_lead(lead_rows()).set_index("census_tract")
    assert out.loc["43.02", "lead_rate"] == 0
    assert not out.loc["43.02", "lead_suppressed"]


def test_lead_duplicate_tract_in_year_is_rejected():
    df = pd.concat([lead_rows(), lead_rows().iloc[[2]]], ignore_index=True)
    with pytest.raises(AssertionError):
        clean.clean_lead(df)


# ---------- readiness ----------
def test_readiness_columns_are_renamed():
    out = clean.clean_readiness(readiness_rows())
    for col in ["census_tract", "poverty_ready", "nonpoverty_percentage", "student_count"]:
        assert col in out.columns


def test_readiness_key_is_stripped():
    out = clean.clean_readiness(readiness_rows())
    assert "2" in out["census_tract"].tolist()


def test_readiness_all_zero_rows_are_treated_as_missing():
    out = clean.clean_readiness(readiness_rows()).set_index("census_tract")
    assert not out.loc["43.02", "shares_valid"]
    assert pd.isna(out.loc["43.02", "ready_overall"])


def test_readiness_derived_rates():
    out = clean.clean_readiness(readiness_rows()).set_index("census_tract")
    assert out.loc["2", "ready_overall"] == pytest.approx(0.081081 + 0.162162)
    assert out.loc["2", "ready_poverty"] == pytest.approx(0.162162 / 0.621622)


def test_readiness_rate_is_missing_when_group_has_no_students():
    out = clean.clean_readiness(readiness_rows()).set_index("census_tract")
    assert pd.isna(out.loc["44.01", "ready_nonpoverty"])  # no non-poverty students: no divide by zero


def test_readiness_low_count_flag_and_blank_count():
    out = clean.clean_readiness(readiness_rows()).set_index("census_tract")
    assert out.loc["1", "low_count"]
    assert not out.loc["2", "low_count"]
    assert pd.isna(out.loc["43.02", "student_count"])


# ---------- merge ----------
def test_build_dataset_keeps_every_readiness_tract():
    out = clean.build_dataset(readiness_rows(), lead_rows())
    assert len(out) == 4
    assert out["census_tract"].is_unique


def test_build_dataset_flags_usable_and_unusable_tracts():
    out = clean.build_dataset(readiness_rows(), lead_rows()).set_index("census_tract")
    assert not out.loc["2", "insufficient_data"]  # 21-50 students, lead reported
    assert out.loc["1", "insufficient_data"]  # 20 or fewer students and lead suppressed
    assert out.loc["43.02", "insufficient_data"]  # readiness data missing
    assert out.loc["44.01", "insufficient_data"]  # no lead data for this tract


def test_build_dataset_reasons_explain_flags():
    out = clean.build_dataset(readiness_rows(), lead_rows()).set_index("census_tract")
    assert "no lead data" in out.loc["44.01", "insufficient_reason"]
    assert "suppressed" in out.loc["1", "insufficient_reason"]
    assert out.loc["2", "insufficient_reason"] == ""


def test_build_dataset_matches_tracts_despite_whitespace():
    out = clean.build_dataset(readiness_rows(), lead_rows()).set_index("census_tract")
    assert out.loc["2", "lead_rate"] == pytest.approx(0.1325)