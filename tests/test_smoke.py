"""Smoke test for the pipeline's output file. Skipped until run_pipeline.py has been run."""

from pathlib import Path

import pytest

OUT_FILE = Path(__file__).resolve().parent.parent / "code" / "data" / "tracts_clean.geojson"

gpd = pytest.importorskip("geopandas")


@pytest.fixture(scope="module")
def tracts():
    if not OUT_FILE.exists():
        pytest.skip("run `python code/run_pipeline.py` first")
    return gpd.read_file(OUT_FILE)


def test_expected_columns_exist(tracts):
    needed = {"census_tract", "lead_rate", "ready_overall", "ready_poverty", "ready_nonpoverty",
              "insufficient_data", "insufficient_reason", "geometry"}
    assert needed <= set(tracts.columns)


def test_one_row_per_tract(tracts):
    assert tracts["census_tract"].is_unique


def test_every_tract_has_a_shape(tracts):
    assert not tracts.geometry.isna().any()


def test_rates_are_between_zero_and_one(tracts):
    for col in ["lead_rate", "ready_overall", "ready_poverty", "ready_nonpoverty"]:
        values = tracts[col].dropna()
        assert values.between(0, 1).all(), col


def test_usable_tracts_have_both_measures(tracts):
    usable = tracts[~tracts["insufficient_data"].astype(bool)]
    assert len(usable) > 0
    assert usable["lead_rate"].notna().all()
    assert usable["ready_overall"].notna().all()