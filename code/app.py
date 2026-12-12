"""
app.py - Syracuse census tracts: lead exposure and kindergarten readiness.

Run it (from the top folder):  python -m streamlit run code/app.py
Needs:   code/data/tracts_clean.geojson  (made by run_pipeline.py)
"""

from pathlib import Path

import geopandas as gpd
import streamlit as st
from streamlit_folium import folium_static

st.title("Syracuse: Lead Exposure and Kindergarten Readiness")
st.markdown(
    "Which census tracts are hit by both problems? Each tract is ranked on "
    "elevated blood lead (2019) and on kindergarten readiness (2026), and the two "
    "ranks are combined. Grey tracts don't have enough data to rank."
)

HERE = Path(__file__).resolve().parent  # code/
tracts = gpd.read_file(HERE / "data" / "tracts_clean.geojson").to_crs(4326)

# ---- choices ----
st.sidebar.header("Options")
group = st.sidebar.selectbox(
    "Readiness measure",
    ["All students", "Students in poverty", "Students not in poverty"],
)
ready_col = {
    "All students": "ready_overall",
    "Students in poverty": "ready_poverty",
    "Students not in poverty": "ready_nonpoverty",
}[group]
view = st.sidebar.selectbox("Map shows", ["Combined", "Lead only", "Readiness gap only"])
lead_weight = st.sidebar.slider("Weight on lead (Combined only)", 0.0, 1.0, 0.5, 0.05)

# ---- score: percentile rank among tracts with enough data ----
usable = (~tracts["insufficient_data"].astype(bool)) & tracts[ready_col].notna() & tracts["lead_rate"].notna()
tracts["lead_rank"] = tracts.loc[usable, "lead_rate"].rank(pct=True)
tracts["not_ready_rank"] = (1 - tracts.loc[usable, ready_col]).rank(pct=True)  # low readiness = worse
tracts["combined"] = lead_weight * tracts["lead_rank"] + (1 - lead_weight) * tracts["not_ready_rank"]

score_col = {"Combined": "combined", "Lead only": "lead_rank", "Readiness gap only": "not_ready_rank"}[view]
tracts["score"] = tracts[score_col].round(2)
tracts["lead_pct"] = (tracts["lead_rate"] * 100).round(1)
tracts["ready_pct"] = (tracts[ready_col] * 100).round(1)

# ---- summary numbers ----
col1, col2, col3 = st.columns(3)
col1.metric("Tracts on the map", len(tracts))
col2.metric("Tracts ranked", int(tracts["score"].notna().sum()))
col3.metric("Greyed out (insufficient data)", int(tracts["score"].isna().sum()))

# ---- map ----
st.subheader(f"{view} score (0 = lowest, 1 = highest)")
map_df = tracts[["census_tract", "lead_pct", "ready_pct", "student_count", "insufficient_reason", "score", "geometry"]]
m = map_df.explore(
    column="score",
    cmap="YlOrRd",
    vmin=0,
    vmax=1,
    tooltip=["census_tract", "lead_pct", "ready_pct", "student_count", "score", "insufficient_reason"],
    missing_kwds={"color": "lightgrey", "label": "Insufficient data"},
)
folium_static(m, width=900, height=600)

# ---- top tracts ----
st.subheader("Highest-scoring tracts")
top = tracts.dropna(subset=["score"]).sort_values("score", ascending=False).head(10)
st.dataframe(
    top[["census_tract", "lead_pct", "ready_pct", "student_count", "score"]],
    hide_index=True,
)

st.caption(
    "Lead = % of tested children with elevated blood lead (5+ ug/dL), 2019. "
    "Ready = % of assessed kindergarteners ready, 2026. Ranks show position among "
    "ranked tracts, not size of the difference. Area patterns don't describe individual children."
)