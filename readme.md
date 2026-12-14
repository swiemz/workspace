# Lead Exposure and Kindergarten Readiness in Syracuse

A data pipeline and Streamlit app for IST356. It combines two census-tract datasets to ask
whether tracts with more elevated blood lead levels also have fewer kindergarteners ready for school.

## Data sources

| Source | What it holds | Year used |
|---|---|---|
| [Elevated Blood Lead Levels Among Tested Children by Census Tract, Syracuse, NY (Onondaga County Health Department)](https://onondaga.gov/health-lead/wp-content/uploads/sites/197/2025/06/LeadTesting.xlsx) | % of tested children under 18 with blood lead of 5+ ug/dL, by tract and year (2013-2019) | 2019 (most recent) |
| Kindergarten readiness by tract (GeoJSON) - `https://services6.arcgis.com/bdPqSfflsdgFRVVM/arcgis/rest/services/Kindergarten_Readiness_by_Census_Block_2025/FeatureServer/0/query?outFields=*&where=1%3D1&f=geojson` | Share of assessed students who are ready / not ready, split by poverty status, with tract shapes | 2026 |

## How the pipeline works

1. **Source files** are downloaded and normalized into `cache/processed/` (`code/project.py`, if you use it).
2. **Cleaning** (`code/clean.py`):
   - Lead: drop footnote rows, keep 2019, keep suppressed values as missing (never zero).
   - Readiness: rename the truncated GeoJSON columns, turn records whose four shares don't sum to 1 into missing values, derive readiness rates (overall, poverty, non-poverty).
   - Tract numbers are strings with whitespace removed, so `5.01` matches `5.01`.
3. **Merge** (`code/run_pipeline.py`): lead is joined onto the readiness shapes by tract number (one row per tract). Each tract gets `insufficient_data` and a reason.
4. **Output**: `code/data/tracts_clean.geojson`, read by the app.

A tract is **insufficient data** if its readiness data is missing, it has 20 or fewer assessed students, its lead value is suppressed (fewer than 10 children tested), or it has no lead data. These tracts are shown in grey with no data.

## Run it

From the top folder:

```
python -m pip install -r requirements.txt
python code/run_pipeline.py
python -m streamlit run code/app.py
```

- **Map page** (`code/app.py`): each tract is compared with the median tract on lead and on readiness and placed in one of four groups. The page reports the share of higher-lead tracts that have below-median readiness, next to the same share for lower-lead tracts.
- **Explore page** (`code/pages/explore.py`): data quality, why tracts were greyed out, and a scatter plot with correlation.

## Tests

```
python -m pytest
```

`tests/test_clean.py` checks the cleaning and merge rules on small sample data.
`tests/test_pipeline_output.py` checks the output file and is skipped until the pipeline has run.

## Project layout

```
code/
  app.py              Streamlit map page
  clean.py            cleaning and merge functions
  run_pipeline.py     builds code/data/tracts_clean.geojson
  project.py          download and normalize source files
  pages/explore.py    data exploration page
  data/               raw GeoJSON/Excel and pipeline output
cache/processed/      normalized CSV files
tests/                pytest tests
exploratory.ipynb     exploratory version of the analysis
```

## Limitations

- The two measures come from different years (lead 2019, readiness 2026) and different groups (children under 18 tested for lead vs. kindergarteners assessed).
- Many tracts have few assessed students, so their readiness shares are unstable; those tracts are excluded from comparisons.
- "High" and "low" mean above or below the median tract, which is an arbitrary cutoff.
- Results describe tracts, not individual children, and a relationship between lead and readiness does not show that one causes the other. Both are linked to factors such as poverty and housing age.

## AI Use:
-I used my Syracuse Claude account for heavy support in coding, using my ideas and the structure from previous assignments to help guide my suggestions. I used it heavily in the creation phase, and did more of the heavy lifting when it came to making visual changes and editing the style of my streamlit outputs.

