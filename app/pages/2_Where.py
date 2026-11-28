"""W2 Where: are there kinds of places, beyond busy and quiet?

Default numbers come from workflows/w2_where/outputs/results.json. The controls re-run the cheap
parts live on the small committed tables: DBSCAN labels are precomputed for every grid setting,
and the district mix (938 rows by 10 families) is re-clustered on the spot.
"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from shared.paths import CORE_END, CORE_START, ROOT  # noqa: E402
from workflows.w2_where import data, figures, hotspots, mix  # noqa: E402
from workflows.w2_where.build import mix_run  # noqa: E402

st.set_page_config(page_title="W2 Where", layout="wide")
YEARS = f"{CORE_START[:4]}-{CORE_END[:4]}"


# ---------- cached loaders ----------

@st.cache_data
def w2_results() -> dict:
    return data.results()


@st.cache_data
def stacks() -> pd.DataFrame:
    return data.coordinate_stacks()


@st.cache_data
def polygons() -> pd.DataFrame:
    return data.polygons()


@st.cache_data
def district_table() -> pd.DataFrame:
    return data.district_table()


@st.cache_data
def labels(radius: int, min_records: int) -> pd.Series:
    return data.dbscan_labels(radius, min_records)


@st.cache_data
def live_mix(min_records: int, k: int) -> dict:
    """Iteration 2 for the chosen threshold and k, with the tables the figures need."""
    table = district_table()
    run = mix_run(table, min_records, k)
    scores = pd.DataFrame({"rd": run["counts"].index, "PC1": run["pca"]["scores"]["PC1"].to_numpy(),
                           "PC2": run["pca"]["scores"]["PC2"].to_numpy(), "type": run["types"],
                           "counts_cluster": run["count_types"], "volume_quartile": run["volume"].to_numpy()})
    districts = scores.merge(table[["rd", "cx", "cy", "has_polygon"]], on="rd")
    keep = ["silhouette", "nmi_counts_volume", "nmi_mix_volume", "nmi_mix_division", "nmi_counts_division",
            "join_count", "divisions_with_all_types", "divisions"]
    return {"scores": scores, "districts": districts, "loadings": run["pca"]["loadings"],
            "explained": run["pca"]["explained"].to_dict(),
            "profiles": mix.type_profiles(run["counts"], run["types"]), **{key: run[key] for key in keep}}


r = w2_results()
d, i1, i2 = r["data"], r["iteration1"], r["iteration2"]
conc = i1["concentration"]
grid = pd.DataFrame(i1["dbscan_grid"])

st.title("W2 Where: are there kinds of places, beyond busy and quiet?")
st.image(str(ROOT / "workflows/w2_where/figures/w2_09_workflow.png"), width="stretch")

# ---------- iteration 1 ----------
st.header("Iteration 1: density and DBSCAN hotspots")
c1, c2, _ = st.columns([0.45, 0.27, 0.28])  # empty right column: the webcam covers the bottom-right corner
with c1:
    st.plotly_chart(figures.fig_density(stacks(), polygons()), width="stretch")
with c2:
    st.markdown(f"""
{d['located_records']:,} of {d['core_records']:,} records ({YEARS}) have coordinates. They sit on only
**{conc['coordinates']:,} distinct points**: addresses are rounded to the hundred-block, so every report
from one block or one large site shares one coordinate. **{conc['coords_with_100_plus']:,} points hold 100
or more records** ({conc['share_records_on_100_plus']:.0%} of all), and {conc['coords_holding_half_of_records']:,}
points ({conc['coords_holding_half_of_records'] / conc['coordinates']:.0%}) hold half of them.

M1 is DBSCAN on these points, each weighted by its records: a point is a core point when at least
*min records* lie within the radius. Pick a setting below.
""")

c1, c2 = st.columns(2)
radius = c1.select_slider("DBSCAN radius (m)", hotspots.RADII_M, value=50, key="radius")
min_records = c2.select_slider("Minimum records for a core point", hotspots.MIN_RECORDS, value=100, key="min_records")
row = grid[(grid["radius_m"] == radius) & (grid["min_records"] == min_records)].iloc[0]
m = st.columns(4)
m[0].metric("Clusters", f"{row['clusters']:,.0f}")
m[1].metric("Clusters of 1-3 coordinates", f"{row['share_small']:.0%}")
m[2].metric("Largest cluster, share of all records", f"{row['largest_share']:.1%}")
m[3].metric("Spearman, hotspot vs all records by division", f"{row['division_spearman']:.2f}")
st.plotly_chart(figures.fig_dbscan_three(stacks(), {radius: labels(radius, min_records)}, {radius: row},
                                         polygons()), width="stretch")
with st.expander("Every setting of the grid"):
    st.dataframe(grid.rename(columns={"radius_m": "radius (m)", "share_small": "share of clusters with 1-3 coords",
                                      "largest_share": "largest cluster share", "clustered_share": "records in clusters"}),
                 hide_index=True)

st.header("Iteration 1, view of the model: what is a hotspot here?")
st.plotly_chart(figures.fig_stacks(stacks(), i1["top_stacks"]), width="stretch")
f50, f200 = i1["dbscan_figure"]["50"], i1["dbscan_figure"]["200"]
st.caption(f"The largest stacks hold hundreds of records each, shown by rank and division only. "
           f"At 50 m, {f50['share_small']:.0%} of clusters are one to three coordinates, so DBSCAN finds addresses. "
           f"At 200 m, one cluster holds {f200['largest_share']:.0%} of all records: the dense centre chains into one cluster. "
           f"At every setting, hotspot records per division rank like division totals (Spearman "
           f"{grid['division_spearman'].min():.2f} to {grid['division_spearman'].max():.2f}).")
st.info("**K1.** A hotspot is whatever the radius makes it: single addresses at 50 m, one cluster with half of all records at 200 m. Either "
        "way it ranks places by how many reports they produce, which A1 already showed. Distance here measures "
        "how addresses are rounded, not neighbourhoods.")

# ---------- feedback loop ----------
st.header("Feedback loop: change the unit, compare mix instead of volume")
st.markdown("""
Count records by **reporting district** and crime family, keep districts with enough records, add 0.5 to every
cell, turn counts into shares and apply the **centred log-ratio** (clr): the log of each share minus the mean log
share of that district. Shares sum to one, so they cannot vary freely; after the clr, Euclidean distance compares
mixes properly. The transform removes most of the volume signal; the 0.5 pseudocount leaves some size dependence. Coordinates are not given to any model below.
""")
c1, c2 = st.columns(2)
min_district = c1.select_slider("Minimum records per district", [100, 300, 1000], value=mix.MIN_DISTRICT_RECORDS,
                                key="min_district")
k = c2.slider("Number of types, k", 2, 8, i2["k"], key="k")
live = live_mix(min_district, k)
jc = live["join_count"]

# ---------- iteration 2 ----------
st.header("Iteration 2: the crime mix of districts")
m = st.columns(5)
m[0].metric("Districts", f"{len(live['scores']):,}")
m[1].metric("Silhouette", f"{live['silhouette']:.2f}")
m[2].metric("NMI with volume: counts / mix", f"{live['nmi_counts_volume']:.2f} / {live['nmi_mix_volume']:.2f}")
m[3].metric("Same type among 6 nearest", f"{jc['observed']:.1%}", f"chance {jc['perm_mean']:.1%}", delta_color="off", delta_arrow="off")
m[4].metric("NMI with division", f"{live['nmi_mix_division']:.2f}")

# the right 30% stays empty: the presenter's webcam covers the bottom-right corner of the recording
st.columns([0.7, 0.3])[0].plotly_chart(figures.fig_types(live["districts"], polygons(), live["profiles"]),
                                       width="stretch")
st.caption(f"k = {k}: {jc['observed']:.1%} of a district's six nearest districts share its type, against "
           f"{jc['perm_mean']:.1%} when types are shuffled (highest of {jc['n_perm']} shuffles "
           f"{jc['perm_max']:.0%}). {live['divisions_with_all_types']} of {live['divisions']} divisions contain all "
           f"{k} types. Types describe what is reported, never the people who live there.")

st.columns([0.7, 0.3])[0].plotly_chart(figures.fig_counts_vs_mix(live["scores"], live), width="stretch")
st.caption("Clustering the same districts on log counts sorts them by volume. Clustering their log-ratio mix "
           "does not: busy and quiet districts end up in every type.")

c1, c2 = st.columns([0.4, 0.6])
with c1:
    st.plotly_chart(figures.fig_biplot(live["scores"], live["loadings"], live["explained"]), width="stretch")
with c2:
    ends = {pc: figures.pc_ends(live["loadings"], pc) for pc in ["PC1", "PC2"]}
    st.plotly_chart(figures.fig_pc_maps(live["districts"], polygons(), live["explained"], ends), width="stretch")
st.caption(f"PC1 ({live['explained']['PC1']:.0%} of the variance) runs from assault and robbery to burglary and "
           "theft from vehicles; PC2 separates other theft (shops) from identity theft and vehicle theft. Both "
           "maps are smooth even though no model was given a coordinate.")

st.plotly_chart(figures.fig_k_selection(data.k_selection(), i2["k"], i2["stability_threshold"]), width="stretch")
st.caption(f"Computed at {mix.MIN_DISTRICT_RECORDS} records per district. k = {i2['k']} is the largest k whose types "
           f"come back under resampling (mean ARI at least {i2['stability_threshold']}). The silhouette stays "
           "at about 0.25 or below, so the types are a gradient cut into groups for the map, not sharp classes.")

st.header("Knowledge")
mo = i2["moran"]
st.markdown(f"""
- **K1.** DBSCAN hotspots in this data are stacks of records on single geocoded points; the radius decides
  what a hotspot is, from single addresses to half the city, and every setting re-ranks volume.
- **K2** (saved default: districts with 300+ records, k = 3). Once volume is taken out, crime mix still varies along a few axes (PC1 {i2['pca_explained']['PC1']:.0%},
  PC2 {i2['pca_explained']['PC2']:.0%} of the variance), and the variation is **spatially coherent** (Moran's I
  {mo['PC1']['I']:.2f} for PC1 and {mo['PC2']['I']:.2f} for PC2, p = {mo['PC1']['p_value']:.3f}). It is **almost unrelated
  to volume** (NMI {i2['nmi']['nmi_mix_volume']:.2f} between the type labels and volume quartile) and only weakly follows the 21 division borders A1 mapped
  (NMI {i2['nmi']['nmi_mix_division']:.2f}).
""")
st.caption("Counts are reports, not crime or risk. There is no population denominator, so a type says what is "
           "reported in a district, not how safe it is. Nothing is claimed below reporting-district level.")
