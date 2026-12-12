"""
run_pipeline.py - clean both sources, merge them, and write the file the map reads.

Run it (from the top folder):  python code/run_pipeline.py
Reads:   code/data/readiness.geojson
         cache/processed/lead_by_tract_year.csv
Writes:  code/data/tracts_clean.geojson
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd

from clean import build_dataset

HERE = Path(__file__).resolve().parent  # code/
ROOT = HERE.parent  # top folder

READINESS_FILE = HERE / "data" / "readiness.geojson"
LEAD_FILE = ROOT / "cache" / "processed" / "lead_by_tract_year.csv"
OUT_FILE = HERE / "data" / "tracts_clean.geojson"


def main():
    readiness = gpd.read_file(READINESS_FILE)
    lead = pd.read_csv(LEAD_FILE, dtype={"census_tract": str})

    tracts = build_dataset(readiness, lead)

    # GeoJSON needs plain text, not a pandas categorical
    tracts["student_count"] = tracts["student_count"].astype(str).replace("nan", "")
    tracts.to_file(OUT_FILE, driver="GeoJSON")

    print(f"Wrote {len(tracts)} tracts to {OUT_FILE}")
    print(f"Readiness shares sum to 1: {int(tracts['shares_valid'].sum())} of {len(tracts)} tracts")
    print(tracts["insufficient_data"].value_counts().rename({True: "insufficient", False: "usable"}))


if __name__ == "__main__":
    main()