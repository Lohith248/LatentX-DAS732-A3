"""Run the whole W2 "Where" compute pipeline and write its outputs.

Reads data/processed/incidents.parquet (built by shared.prepare) and the district polygons in
data/reference/, and writes tables and results.json to workflows/w2_where/outputs/.
Run: python -m workflows.w2_where.build
"""
import json
import time

import numpy as np
import pandas as pd

from shared import paths, style
from workflows.w2_where import data, figures, hotspots, mix, spatial

OUT = data.OUT
FIGURES = paths.ROOT / "workflows" / "w2_where" / "figures"
COLUMNS = ["lat", "lon", "location", "rd", "area_name", "bureau", "crime_family", "premise_family", "in_core"]
TOP_STACKS = 12
SENSITIVITY_K = [2, 3, 4, 5, 6]
SENSITIVITY_MIN_RECORDS = [100, 300, 1000]


def rounded(value, digits: int = 4):
    """Round floats only when writing JSON."""
    if isinstance(value, dict):
        return {str(k): rounded(v, digits) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [rounded(v, digits) for v in value]
    if isinstance(value, (float, np.floating)):
        return round(float(value), digits)
    if isinstance(value, (np.integer, np.bool_)):
        return value.item()
    return value


def district_table(core: pd.DataFrame, polygons: pd.DataFrame) -> pd.DataFrame:
    """Every district code in 2020-2023: family counts, total, division, bureau, centre, polygon flag."""
    counts = mix.district_family_counts(core)
    places = core.groupby("rd", observed=True)[["area_name", "bureau"]].first()
    centres = spatial.district_centres(core, polygons)
    table = counts.assign(total=counts.sum(axis=1)).join(places).join(centres[["cx", "cy"]])
    table["has_polygon"] = table.index.isin(polygons["rd"])  # codes with no located record have no centre
    return table.rename_axis("rd").reset_index()


def stack_section(stacks: pd.DataFrame, grid: pd.DataFrame) -> dict:
    top = stacks.head(TOP_STACKS).assign(place=lambda d: d["top_location"].map(hotspots.PLACE_NAMES))
    fig_rows = grid[grid["min_records"] == hotspots.FIGURE_MIN_RECORDS].set_index("radius_m")
    return {"concentration": hotspots.ranked_curve(stacks),
            "top_stacks": top[["top_location", "place", "area_name", "records", "addresses", "top_family",
                               "top_family_share"]].replace({np.nan: None}).to_dict(orient="records"),
            "dbscan_grid": grid.to_dict(orient="records"),
            "dbscan_figure": {str(r): fig_rows.loc[r].to_dict() for r in hotspots.FIGURE_RADII}}


def mix_run(table: pd.DataFrame, min_records: int, k: int) -> dict:
    """Iteration 2 for one setting: clr, PCA, k-means types, and the checks that volume and borders are gone."""
    families = [c for c in table.columns if c in style.FAMILY_COLOURS]
    t = table.set_index("rd")
    counts = mix.keep_districts(t[families], min_records)
    features = mix.clr(counts)
    p = mix.pca(features)
    types = mix.order_types(mix.kmeans_labels(features, k), p["scores"]["PC1"])
    count_types = mix.kmeans_labels(mix.log_counts(counts), k)
    volume = mix.volume_quartile(counts)
    division = t.loc[counts.index, "area_name"]
    nbrs = spatial.neighbours(t.loc[counts.index, ["cx", "cy"]].to_numpy())
    return {"counts": counts, "features": features, "pca": p, "types": types, "count_types": count_types,
            "volume": volume, "nbrs": nbrs, "silhouette": mix.silhouette(features, types),
            "nmi_counts_volume": mix.nmi(count_types, volume), "nmi_mix_volume": mix.nmi(types, volume),
            "nmi_mix_division": mix.nmi(types, division), "nmi_counts_division": mix.nmi(count_types, division),
            "join_count": spatial.join_count_test(types, nbrs),
            "divisions_with_all_types": int((pd.Series(types, index=counts.index).groupby(division).nunique()
                                             == k).sum()),
            "divisions": int(division.nunique())}


def mix_section(table: pd.DataFrame, core: pd.DataFrame) -> tuple[dict, dict]:
    families = [c for c in table.columns if c in style.FAMILY_COLOURS]
    all_counts = table.set_index("rd")[families]
    kept = mix.keep_districts(all_counts)
    selection = mix.k_selection(mix.clr(kept))
    k = mix.choose_k(selection)
    run = mix_run(table, mix.MIN_DISTRICT_RECORDS, k)
    p = run["pca"]
    scores = p["scores"]
    premise = (core[core["rd"].isin(kept.index)].assign(type=lambda d: d["rd"].map(
        pd.Series(run["types"], index=kept.index))).groupby(["type", "premise_family"], observed=True).size()
        .unstack(fill_value=0))
    premise_share = premise.div(premise.sum(axis=1), axis=0)
    section = {
        "min_district_records": mix.MIN_DISTRICT_RECORDS, "pseudocount": mix.PSEUDOCOUNT,
        "districts_kept": int(len(kept)), "districts_all": int(len(all_counts)),
        "share_records_kept": float(kept.to_numpy().sum() / all_counts.to_numpy().sum()),
        "min_cell_kept": int(kept.to_numpy().min()),
        "kept_without_polygon": table.set_index("rd").loc[kept.index].query("~has_polygon").index.tolist(),
        "pca_explained": p["explained"].head(5).to_dict(),
        "pca_loadings": p["loadings"][["PC1", "PC2", "PC3"]].to_dict(orient="index"),
        "pc1_volume_spearman": float(scores["PC1"].corr(kept.sum(axis=1), method="spearman")),
        "k_selection": selection.to_dict(orient="records"), "k": k, "stability_threshold": mix.STABILITY_THRESHOLD,
        "silhouette": run["silhouette"],
        "ward_ari": float(selection.set_index("k").loc[k, "ward_ari"]),
        "type_sizes": pd.Series(run["types"]).value_counts().sort_index().to_dict(),
        "type_records": kept.sum(axis=1).groupby(run["types"]).sum().to_dict(),
        "type_profiles_log2": mix.type_profiles(kept, run["types"]).to_dict(orient="index"),
        "type_premise_share": premise_share.to_dict(orient="index"),
        "city_premise_share": (premise.sum() / premise.to_numpy().sum()).to_dict(),
        "nmi": {key: run[key] for key in ["nmi_counts_volume", "nmi_mix_volume", "nmi_counts_division",
                                          "nmi_mix_division"]},
        "join_count": run["join_count"],
        "moran": {pc: spatial.moran_test(scores[pc].to_numpy(), run["nbrs"]) for pc in ["PC1", "PC2"]},
        "divisions_with_all_types": run["divisions_with_all_types"], "divisions": run["divisions"],
    }
    district_scores = pd.DataFrame({"rd": kept.index, "PC1": scores["PC1"].to_numpy(),
                                    "PC2": scores["PC2"].to_numpy(), "PC3": scores["PC3"].to_numpy(),
                                    "type": run["types"], "counts_cluster": run["count_types"],
                                    "volume_quartile": run["volume"].to_numpy()})
    return section, {"district_scores": district_scores, "k_selection": selection,
                     "loadings": p["loadings"].rename_axis("crime_family").reset_index()}


def sensitivity_section(table: pd.DataFrame, k: int) -> dict:
    """Do the K2 statements survive other k and other district thresholds?"""
    out = {"by_k": [], "by_min_records": []}
    for kk in SENSITIVITY_K:
        run = mix_run(table, mix.MIN_DISTRICT_RECORDS, kk)
        out["by_k"].append({"k": kk, "silhouette": run["silhouette"], "nmi_counts_volume": run["nmi_counts_volume"],
                            "nmi_mix_volume": run["nmi_mix_volume"], "nmi_mix_division": run["nmi_mix_division"],
                            "same_type_share": run["join_count"]["observed"],
                            "chance_share": run["join_count"]["perm_mean"],
                            "max_shuffled_share": run["join_count"]["perm_max"]})
    for m in SENSITIVITY_MIN_RECORDS:
        run = mix_run(table, m, k)
        out["by_min_records"].append({"min_records": m, "districts": int(len(run["counts"])),
                                      "silhouette": run["silhouette"], "nmi_mix_volume": run["nmi_mix_volume"],
                                      "same_type_share": run["join_count"]["observed"],
                                      "chance_share": run["join_count"]["perm_mean"]})
    return out


def main() -> None:
    start = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    incidents = pd.read_parquet(paths.INCIDENTS_PARQUET, columns=COLUMNS)
    core = incidents[incidents["in_core"]].drop(columns="in_core")
    polygons = spatial.district_polygons()

    stacks = hotspots.coordinate_stacks(core)
    grid, labels = hotspots.sensitivity_grid(stacks)
    stacks.drop(columns=["x", "y"]).to_parquet(OUT / "coordinate_stacks.parquet", index=False)
    labels.to_parquet(OUT / "dbscan_labels.parquet", index=False)
    grid.to_csv(OUT / "dbscan_grid.csv", index=False)

    table = district_table(core, polygons)
    table.to_csv(OUT / "district_table.csv", index=False)
    no_polygon = table[~table["has_polygon"]]

    results = {
        "data": {"core_records": int(len(core)), "located_records": int(core["lat"].notna().sum()),
                 "unlocated_records": int(core["lat"].isna().sum()), "polygons": int(len(polygons)),
                 "district_codes": int(len(table)), "codes_without_polygon": int(len(no_polygon)),
                 "records_without_polygon": int(no_polygon["total"].sum())},
        "iteration1": stack_section(stacks, grid),
    }
    section, tables = mix_section(table, core)
    results["iteration2"] = section
    results["sensitivity"] = sensitivity_section(table, section["k"])
    for name, df in tables.items():
        df.to_csv(OUT / f"{name}.csv", index=False)

    (OUT / "results.json").write_text(json.dumps(rounded(results), indent=2))
    print_summary(results)
    export_figures()
    print(f"W2 build done in {time.time() - start:.0f} s")


def export_figures() -> None:
    written = figures.export_all(FIGURES, data)
    print(f"Exported {len(written)} W2 figures")


def print_summary(r: dict) -> None:
    d, i1, i2 = r["data"], r["iteration1"], r["iteration2"]
    c = i1["concentration"]
    print(f"Located {d['located_records']:,} of {d['core_records']:,} records on {c['coordinates']:,} coordinates; "
          f"{c['coords_with_100_plus']:,} hold 100 or more")
    for radius, s in i1["dbscan_figure"].items():
        print(f"  DBSCAN {radius} m: {s['clusters']:.0f} clusters, {s['share_small']:.0%} small, "
              f"largest {s['largest_share']:.1%}, division Spearman {s['division_spearman']:.2f}")
    print(f"Districts kept: {i2['districts_kept']} of {i2['districts_all']} ({i2['share_records_kept']:.1%} of records)")
    print("k selection:\n" + pd.DataFrame(i2["k_selection"]).round(3).to_string(index=False))
    print(f"k = {i2['k']}; NMI {i2['nmi']}")
    jc = i2["join_count"]
    print(f"Same type among 6 neighbours {jc['observed']:.3f} vs chance {jc['perm_mean']:.3f} (max {jc['perm_max']:.3f})")
    print("Moran:", {pc: round(m["I"], 3) for pc, m in i2["moran"].items()})


if __name__ == "__main__":
    main()
