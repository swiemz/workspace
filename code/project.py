"""Download and normalize Syracuse kindergarten-readiness and lead data."""

from __future__ import annotations

import argparse
import csv
import json
import re
import tempfile
from pathlib import Path
from typing import Iterable, Sequence

import requests

try:
    from openpyxl import load_workbook
except ImportError:
    load_workbook = None


ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "cache"
PROCESSED = CACHE / "processed"
READINESS_CSV = CACHE / "readiness_manual.csv"
READINESS_GEOJSON = CACHE / "readiness.geojson"
LEAD_WORKBOOK = CACHE / "LeadTesting.xlsx"
READINESS_URL = (
    "https://services6.arcgis.com/bdPqSfflsdgFRVVM/arcgis/rest/services/"
    "Kindergarten_Readiness_by_Census_Block_2025/FeatureServer/0/query"
    "?outFields=*&where=1%3D1&f=geojson"
)
LEAD_URL = (
    "https://onondaga.gov/health-lead/wp-content/uploads/sites/197/2025/06/"
    "LeadTesting.xlsx"
)

READINESS_COLUMNS = (
    "census_tract",
    "nonpoverty_not_ready",
    "nonpoverty_ready",
    "nonpoverty_percentage",
    "poverty_not_ready",
    "poverty_ready",
    "poverty_percentage",
    "student_count",
)
READINESS_FIELD_ALIASES = {
    "census_tract": ("Cnss_Tr", "Census_Tract", "Census Tract"),
    "nonpoverty_not_ready": ("NnPv_NR", "NonPoverty_NotReady"),
    "nonpoverty_ready": ("NnPvr_R", "NonPoverty_Ready"),
    "nonpoverty_percentage": ("NnPvrtP", "NonPovertyPercentage"),
    "poverty_not_ready": ("Pvrt_NR", "Poverty_NotReady"),
    "poverty_ready": ("Pvrty_R", "Poverty_Ready"),
    "poverty_percentage": ("PvrtyPr", "PovertyPercentage"),
    "student_count": ("StdntCn", "StudentCount"),
}
LEAD_OUTPUT_COLUMNS = (
    "census_tract",
    "year",
    "pct_tested_children_ebll_5plus",
    "suppressed",
)


def word_count(text: str) -> int:
    """Return the number of words in text."""
    return len(text.split())


def shout(text: str) -> str:
    """Return text in upper case with an exclamation point."""
    return text.strip().upper() + "!"


def _normalized_name(name: object) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).casefold())


def _tract_id(value: object) -> str:
    if value is None or value == "":
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))

    text = str(value).strip()
    # CSV sources commonly serialize a whole-number tract as 123.0 while
    # workbook sources serialize it as the integer 123.
    if re.fullmatch(r"[+-]?\d+\.0+", text):
        integer_part = text.split(".", 1)[0]
        if integer_part.startswith("+"):
            integer_part = integer_part[1:] or "0"
        return integer_part
    return text


def normalize_readiness_record(record: dict) -> dict:
    """Map known ArcGIS field names and aliases to stable output columns."""
    by_name = {_normalized_name(key): value for key, value in record.items()}
    normalized = {}
    for output_name, aliases in READINESS_FIELD_ALIASES.items():
        value = next(
            (
                by_name[_normalized_name(alias)]
                for alias in aliases
                if _normalized_name(alias) in by_name
            ),
            "",
        )
        if output_name == "census_tract":
            normalized[output_name] = _tract_id(value)
        else:
            normalized[output_name] = "" if value is None else value
    if not normalized["census_tract"]:
        raise ValueError("Readiness record is missing its Census_Tract value")
    return normalized


def read_readiness_records(path: Path) -> list[dict]:
    """Read either the supplied CSV or downloaded GeoJSON into normalized rows."""
    if path.suffix.casefold() == ".csv":
        with path.open(newline="", encoding="utf-8-sig") as source:
            return [
                normalize_readiness_record(row)
                for row in csv.DictReader(source)
            ]

    with path.open(encoding="utf-8") as source:
        collection = json.load(source)
    if collection.get("type") != "FeatureCollection":
        raise ValueError(f"{path} is not a GeoJSON FeatureCollection")
    return [
        normalize_readiness_record(feature.get("properties") or {})
        for feature in collection.get("features", [])
    ]


def _year(value: object) -> int | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        numeric = float(value)
        if numeric.is_integer():
            year = int(numeric)
            if 1900 <= year <= 2100:
                return year
    elif isinstance(value, str):
        text = value.strip()
        if re.fullmatch(r"\d+(?:\.0+)?", text):
            year = int(float(text))
            if 1900 <= year <= 2100:
                return year
    return None


def reshape_lead_rows(
    header: Sequence[object], body_rows: Iterable[Sequence[object]]
) -> list[dict]:
    """Convert the workbook's tract-by-year table to one row per tract/year."""
    if not header or _normalized_name(header[0]) != "censustract":
        raise ValueError("Lead worksheet header must start with 'Census Tract'")

    year_columns = [
        (index, _year(value))
        for index, value in enumerate(header[1:], start=1)
        if _year(value) is not None
    ]
    if not year_columns:
        raise ValueError("Lead worksheet has no year columns")

    result = []
    for row in body_rows:
        if not row or row[0] is None or str(row[0]).strip() == "":
            continue
        tract = _tract_id(row[0])
        for index, year in year_columns:
            value = row[index] if index < len(row) else None
            if value is None or str(value).strip() == "":
                rate, suppressed = "", False
            elif isinstance(value, (int, float)):
                rate, suppressed = value, False
            elif str(value).strip().casefold() == "suppressed":
                rate, suppressed = "", True
            elif re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)", str(value).strip()):
                numeric = float(str(value).strip())
                rate, suppressed = (int(numeric) if numeric.is_integer() else numeric), False
            else:
                raise ValueError(
                    f"Unexpected lead value for tract {tract}, {year}: {value!r}"
                )
            result.append(
                {
                    "census_tract": tract,
                    "year": year,
                    "pct_tested_children_ebll_5plus": rate,
                    "suppressed": suppressed,
                }
            )
    return result


def read_lead_workbook(path: Path) -> list[dict]:
    if load_workbook is None:
        raise RuntimeError(
            "The openpyxl package is required to read the lead workbook"
        )
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        worksheet = workbook["Lead Testing Data by CT"]
        rows = worksheet.iter_rows(values_only=True)
        for row in rows:
            if row and _normalized_name(row[0]) == "censustract":
                return reshape_lead_rows(row, rows)
        raise ValueError(
            "Could not find a 'Census Tract' header in the lead worksheet"
        )
    finally:
        workbook.close()


def _download_if_needed(url: str, destination: Path, refresh: bool) -> None:
    if destination.exists() and not refresh:
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_file = tempfile.NamedTemporaryFile(
        dir=destination.parent,
        prefix=destination.name + ".",
        suffix=".download",
        delete=False,
    )
    temporary_path = Path(temporary_file.name)
    temporary_file.close()
    try:
        response = requests.get(url, timeout=60)
        response.raise_for_status()
        temporary_path.write_bytes(response.content)
        temporary_path.replace(destination)
    finally:
        temporary_path.unlink(missing_ok=True)


def _write_csv(path: Path, columns: Sequence[str], records: Iterable[dict]) -> int:
    count = 0
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=columns)
        writer.writeheader()
        for record in records:
            writer.writerow(record)
            count += 1
    return count


def run_pipeline(refresh: bool = False) -> dict:
    """Fetch source files as needed, normalize both datasets, and summarize."""
    CACHE.mkdir(exist_ok=True)
    PROCESSED.mkdir(exist_ok=True)

    if READINESS_CSV.exists():
        readiness_path = READINESS_CSV
        readiness_source = str(READINESS_CSV.relative_to(ROOT))
    else:
        _download_if_needed(READINESS_URL, READINESS_GEOJSON, refresh)
        readiness_path = READINESS_GEOJSON
        readiness_source = READINESS_URL

    _download_if_needed(LEAD_URL, LEAD_WORKBOOK, refresh)
    readiness_records = read_readiness_records(readiness_path)
    lead_records = read_lead_workbook(LEAD_WORKBOOK)

    readiness_output = PROCESSED / "readiness_by_tract.csv"
    lead_output = PROCESSED / "lead_by_tract_year.csv"
    readiness_count = _write_csv(
        readiness_output, READINESS_COLUMNS, readiness_records
    )
    lead_count = _write_csv(lead_output, LEAD_OUTPUT_COLUMNS, lead_records)

    years = sorted({row["year"] for row in lead_records})
    readiness_tracts = {row["census_tract"] for row in readiness_records}
    lead_tracts = {row["census_tract"] for row in lead_records}
    summary = {
        "readiness_source": readiness_source,
        "readiness_records": readiness_count,
        "readiness_only_tract_labels": len(readiness_tracts - lead_tracts),
        "readiness_output": str(readiness_output.relative_to(ROOT)),
        "lead_source": LEAD_URL,
        "lead_records": lead_count,
        "lead_tracts": len(lead_tracts),
        "lead_only_tract_labels": len(lead_tracts - readiness_tracts),
        "lead_years": years,
        "lead_suppressed_records": sum(row["suppressed"] for row in lead_records),
        "lead_output": str(lead_output.relative_to(ROOT)),
        "shared_tract_labels": len(readiness_tracts & lead_tracts),
        "summary_output": str((PROCESSED / "source_summary.json").relative_to(ROOT)),
    }
    summary_path = PROCESSED / "source_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="redownload remote source files instead of reusing cached copies",
    )
    args = parser.parse_args()
    print(shout("hello from my ist356 project"))
    summary = run_pipeline(refresh=args.refresh)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

