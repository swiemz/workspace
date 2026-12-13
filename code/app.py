"""
app.py - Syracuse census tracts: lead exposure and kindergarten readiness.

Run it (from the top folder):  python -m streamlit run code/app.py
Needs:   code/data/tracts_clean.geojson  (made by run_pipeline.py)
"""

from pathlib import Path

import geopandas as gpd
import streamlit as st
from streamlit_folium import folium_static

GROUP_COLORS = {
    "High lead, low readiness": "#b2182b",
    "High lead, higher readiness": "#ef8a62",
    "Lower lead, low readiness": "#67a9cf",
    "Lower lead, higher readiness": "#d1e5f0",
}


def percent(x):
    return f"{x * 100:.0f}%"


st.title("Syracuse: Lead Exposure and Kindergarten Readiness")
st.markdown(
    "Are tracts with more elevated blood lead also less ready for kindergarten? "
    "Each tract is compared with the middle (median) tract on both measures. "
    "Grey tracts don't have enough data to compare."
)

HERE = Path(__file__).resolve().parent  # code/
tracts = gpd.read_file(HERE / "data" / "tracts_clean.geojson").to_crs(4326)

# ---- choice ----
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

# ---- split into usable and grey tracts ----
is_usable = (~tracts["insufficient_data"].astype(bool)) & tracts[ready_col].notna() & tracts["lead_rate"].notna()
usable = tracts[is_usable].copy()
grey = tracts[~is_usable]

if len(usable) < 4:
    st.warning("Not enough tracts with data for this selection.")
    st.stop()

# ---- group each usable tract: above/below the median on each measure ----
high_lead = usable["lead_rate"] > usable["lead_rate"].median()
low_ready = usable[ready_col] < usable[ready_col].median()

usable["Group"] = "Lower lead, higher readiness"
usable.loc[~high_lead & low_ready, "Group"] = "Lower lead, low readiness"
usable.loc[high_lead & ~low_ready, "Group"] = "High lead, higher readiness"
usable.loc[high_lead & low_ready, "Group"] = "High lead, low readiness"

usable["Tract"] = usable["census_tract"]
usable["Elevated lead"] = usable["lead_rate"].map(percent)
usable["Kindergarten ready"] = usable[ready_col].map(percent)

# ---- summary ----
col1, col2 = st.columns(2)
col1.metric("Tracts compared", len(usable))
col2.metric("Greyed out (not enough data)", len(grey))

st.markdown(
    f"**{low_ready[high_lead].mean():.0%}** of higher-lead tracts have below-median readiness, "
    f"compared with **{low_ready[~high_lead].mean():.0%}** of lower-lead tracts."
)

# ---- map: grey layer has geometry only, so no data can show ----
m = None
if len(grey) > 0:
    m = grey[["geometry"]].explore(color="lightgrey", tooltip=False, popup=False)

m = usable[["Tract", "Elevated lead", "Kindergarten ready", "Group", "geometry"]].explore(
    m=m,
    column="Group",
    categorical=True,
    categories=list(GROUP_COLORS),
    cmap=list(GROUP_COLORS.values()),
    tooltip=["Tract", "Elevated lead", "Kindergarten ready"],
    legend=True,
)
folium_static(m, width=900, height=600)

# ---- tracts with both problems ----
st.subheader("Higher lead and lower readiness")
both = usable[usable["Group"] == "High lead, low readiness"].sort_values("lead_rate", ascending=False)
st.dataframe(both[["Tract", "Elevated lead", "Kindergarten ready"]], hide_index=True)

st.caption(
    "Lead = % of tested children with elevated blood lead (5+ ug/dL), 2019. "
    "Ready = % of assessed kindergarteners ready, 2026. 'High' and 'low' mean above or "
    "below the median tract. Area patterns don't describe individual children or show cause."
)