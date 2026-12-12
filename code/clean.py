import numpy as np
import pandas as pd

LEAD_YEAR = 2019

# GeoJSON properties use truncated (10-character) names; map them to readable ones.
READINESS_RENAME = {
    "Cnss_Tr": "census_tract",
    "NnPv_NR": "nonpoverty_not_ready",
    "NnPvr_R": "nonpoverty_ready",
    "NnPvrtP": "nonpoverty_percentage",
    "Pvrt_NR": "poverty_not_ready",
    "Pvrty_R": "poverty_ready",
    "PvrtyPr": "poverty_percentage",
    "StdntCn": "student_count",
}
SHARE_COLS = ["nonpoverty_not_ready", "nonpoverty_ready", "poverty_not_ready", "poverty_ready"]
PCT_COLS = ["nonpoverty_percentage", "poverty_percentage"]
COUNT_ORDER = ["<=20", "21-50", ">=51"]


def clean_tract_key(s: pd.Series) -> pd.Series:
    """String, no whitespace, no trailing '.0' (guards against Excel floats like 44.0)."""
    return s.astype(str).str.strip().str.replace(r"\.0$", "", regex=True)


def clean_lead(df: pd.DataFrame, year: int = LEAD_YEAR) -> pd.DataFrame:
    df = df.copy()
    df["census_tract"] = clean_tract_key(df["census_tract"])
    # Footer/notes rows ("Source:", "Data notes:", ...) are not tract numbers.
    df = df[df["census_tract"].str.fullmatch(r"\d+(\.\d+)?")]
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df = df[df["year"] == year].copy()

    df["lead_rate"] = pd.to_numeric(df["pct_tested_children_ebll_5plus"], errors="coerce")
    df["lead_suppressed"] = df["suppressed"].astype(str).str.strip().str.lower().eq("true")
    df.loc[df["lead_suppressed"], "lead_rate"] = np.nan  # suppressed != zero

    assert df["census_tract"].is_unique, "Duplicate tracts in lead data for the chosen year"
    return df[["census_tract", "lead_rate", "lead_suppressed"]]


def clean_readiness(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns=READINESS_RENAME).copy()
    df["census_tract"] = clean_tract_key(df["census_tract"])

    counts = df["student_count"].astype("string").str.strip().replace({"": pd.NA})
    df["student_count"] = pd.Categorical(counts, categories=COUNT_ORDER, ordered=True)

    # The four shares should sum to 1; tracts where they don't are treated as missing.
    df["shares_valid"] = np.isclose(df[SHARE_COLS].sum(axis=1), 1.0, atol=1e-3)
    df.loc[~df["shares_valid"], SHARE_COLS + PCT_COLS] = np.nan

    df["ready_overall"] = df["nonpoverty_ready"] + df["poverty_ready"]
    df["ready_poverty"] = df["poverty_ready"] / df["poverty_percentage"].where(df["poverty_percentage"] > 0)
    df["ready_nonpoverty"] = df["nonpoverty_ready"] / df["nonpoverty_percentage"].where(df["nonpoverty_percentage"] > 0)
    df["low_count"] = (df["student_count"] == "<=20").fillna(False).astype(bool)
    return df


def build_dataset(readiness: pd.DataFrame, lead: pd.DataFrame) -> pd.DataFrame:
    """readiness: GeoDataFrame with raw columns; lead: raw long-format lead table."""
    ready = clean_readiness(readiness)
    lead_clean = clean_lead(lead)

    orphans = set(lead_clean["census_tract"]) - set(ready["census_tract"])
    if orphans:
        print("Lead tracts with no match in readiness/geometry:", sorted(orphans))

    out = ready.merge(lead_clean, on="census_tract", how="left",
                      validate="one_to_one", indicator=True)
    out["lead_missing"] = out["_merge"].eq("left_only")
    out = out.drop(columns="_merge")
    out["lead_suppressed"] = out["lead_suppressed"].eq(True)  # NaN (untested) -> False

    flags = pd.DataFrame({
        "readiness data missing": ~out["shares_valid"],
        "20 or fewer students": out["low_count"],
        "lead suppressed (<10 tested)": out["lead_suppressed"],
        "no lead data": out["lead_missing"],
    })
    out["insufficient_reason"] = flags.apply(lambda r: "; ".join(r.index[r]), axis=1)
    out["insufficient_data"] = out["insufficient_reason"] != ""
    return out