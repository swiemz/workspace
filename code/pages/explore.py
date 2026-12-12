"""
pages/explore.py - look at the cleaned data before trusting the map.

Streamlit adds this file to the sidebar automatically because it is in code/pages/.
"""

from pathlib import Path

import geopandas as gpd
import streamlit as st

st.title("Explore the Data")
st.markdown(
    "Check the merged data before reading the map: how many tracts have enough "
    "data, why the others were greyed out, and how lead and readiness relate."
)

HERE = Path(__file__).resolve().parent.parent  # code/
tracts = gpd.read_file(HERE / "data" / "tracts_clean.geojson")
df = tracts.drop(columns="geometry")  # plain table for charts and tables
df["insufficient_data"] = df["insufficient_data"].astype(bool)

# ---- data quality ----
col1, col2, col3 = st.columns(3)
col1.metric("Tracts", len(df))
col2.metric("Usable", int((~df["insufficient_data"]).sum()))
col3.metric("Insufficient data", int(df["insufficient_data"].sum()))

st.subheader("Why tracts were greyed out")
st.dataframe(
    df.loc[df["insufficient_data"], ["census_tract", "student_count", "insufficient_reason"]],
    hide_index=True,
)

# ---- relationship between the two measures ----
usable = df[~df["insufficient_data"]].copy()
usable["lead_pct"] = usable["lead_rate"] * 100
usable["ready_pct"] = usable["ready_overall"] * 100

st.subheader("Lead vs. kindergarten readiness (usable tracts)")
st.scatter_chart(usable, x="lead_pct", y="ready_pct")
st.write(f"Correlation: {usable['lead_rate'].corr(usable['ready_overall']):.2f}")
st.caption(
    "Each dot is one tract. Lead = % of tested children with elevated blood lead (2019); "
    "ready = % of assessed kindergarteners ready (2026). A correlation does not show cause."
)

# ---- full table ----
st.subheader("All tracts")
st.dataframe(df.drop(columns=["FID"], errors="ignore"), hide_index=True)