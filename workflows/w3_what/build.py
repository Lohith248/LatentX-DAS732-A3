"""Run the whole W3 "What" compute pipeline and write its outputs.

Reads data/processed/incidents.parquet and data/reference/mo_codes.csv, writes tables and
results.json to workflows/w3_what/outputs/. Run: python -m workflows.w3_what.build
"""
import json
import time

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from shared import paths, style
from workflows.w3_what import classify, data, features as F, figures, rules

OUT = data.OUT
FIGURES = paths.ROOT / "workflows" / "w3_what" / "figures"
W1_RESULTS = paths.ROOT / "workflows" / "w1_when" / "outputs" / "results.json"
N_TRAIN, N_TEST = 150_000, 50_000           # fixed samples for the main models
N_GRID_TRAIN, N_GRID_TEST = 50_000, 20_000  # smaller samples for the threshold grid
N_IMPORTANCE = 20_000
N_RULE_BASKETS = 200_000
PURITY, FREQUENCY = 0.9, 0.2
GRID_PURITY = [0.8, 0.85, 0.9, 0.95]
GRID_FREQUENCY = [0.1, 0.2, 0.3]
CROSS_FAMILY_MIN_SHARE = 0.01               # codes on at least 1% of records, for the cross-family list
FAMILIES = sorted(style.FAMILY_COLOURS)     # the ten A1 crime families


def rounded(value, digits: int = 4):
    if isinstance(value, dict):
        return {str(k): rounded(v, digits) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [rounded(v, digits) for v in (sorted(value) if isinstance(value, set) else value)]
    if isinstance(value, (float, np.floating)):
        return round(float(value), digits)
    if isinstance(value, (np.integer, np.bool_)):
        return value.item()
    return value


def mo_frame(X, codes: list[str], keep: list[str], rows: np.ndarray) -> pd.DataFrame:
    idx = [codes.index(c) for c in keep]
    return pd.DataFrame(X[rows][:, idx].toarray(), columns=[f"mo_{c}" for c in keep])


def ladder_section(df, X, codes, studied, tr, te, y) -> tuple[list[dict], dict]:
    """The same tree model on growing sets of inputs; returns the ladder and the fitted context+MO model."""
    ctx = F.context_frame(df)
    flags = df[["mo_blank", "age_blank", "sex_blank"]].astype(int)
    sets = {"flags": flags, "context_no_victim_weapon": ctx.drop(columns=["vict_age", "vict_sex", "weapon_present"]),
            "context": ctx}
    majority = pd.Series(y[tr]).mode().iat[0]
    ladder = [{"set": "majority", "accuracy": float((y[te] == majority).mean()),
               "macro_f1": float(f1_score(y[te], np.full(len(te), majority), average="macro"))}]
    for name, frame in sets.items():
        model = classify.fit_trees(frame.iloc[tr], y[tr])
        pred = model.predict(frame.iloc[te])
        ladder.append({"set": name, **{k: v for k, v in classify.scores(y[te], pred, FAMILIES).items()
                                        if k in ("accuracy", "macro_f1")}})
    fitted = {}
    for name, rows_frame in [("mo", None), ("context_mo", ctx)]:
        frame_tr = mo_frame(X, codes, studied, tr)
        frame_te = mo_frame(X, codes, studied, te)
        if rows_frame is not None:
            frame_tr = pd.concat([rows_frame.iloc[tr].reset_index(drop=True), frame_tr], axis=1)
            frame_te = pd.concat([rows_frame.iloc[te].reset_index(drop=True), frame_te], axis=1)
        model = classify.fit_trees(frame_tr, y[tr])
        s = classify.scores(y[te], model.predict(frame_te), FAMILIES)
        ladder.append({"set": name, "accuracy": s["accuracy"], "macro_f1": s["macro_f1"]})
        fitted[name] = (model, frame_tr, frame_te, s)
    return ladder, fitted


def m1_section(fitted, y, tr, te) -> tuple[dict, pd.DataFrame]:
    model, frame_tr, frame_te, trees = fitted["context_mo"]
    logistic = classify.fit_logistic(frame_tr, y[tr])
    mo_cols = [c for c in frame_te.columns if c.startswith("mo_")]
    groups = {"MO codes": mo_cols, "Weapon field filled": ["weapon_present"], "Victim age": ["vict_age"],
              "Victim sex": ["vict_sex"], "Premise type": ["premise_family"], "Area": ["area"],
              "Time (hour, weekday, month)": ["hour", "weekday", "month"], "Reporting delay": ["delay_days"]}
    sub = F.sample(np.ones(len(frame_te), bool), N_IMPORTANCE, seed=2)
    importance = classify.group_importance(model, frame_te.iloc[sub].reset_index(drop=True), y[te][sub], groups)
    return {"trees": trees, "logistic": classify.scores(y[te], logistic.predict(frame_te), FAMILIES)}, importance


def m2_section(df, X, codes, studied, kept) -> dict:
    """Coded records without vehicle theft: the uncleaned models and the cleaned one on the same records."""
    m2_rows = (~df["mo_blank"] & (df["crime_family"] != "Vehicle theft")).to_numpy()
    train, test = F.split(df)
    tr, te = F.sample(train & m2_rows, N_TRAIN), F.sample(test & m2_rows, N_TEST, seed=1)
    y = df["crime_family"].astype(str).to_numpy()
    fams = [f for f in FAMILIES if f != "Vehicle theft"]
    ctx = F.context_frame(df)
    out = {"families": fams, "train": int(len(tr)), "test": int(len(te)),
           "family_shares": (df.loc[m2_rows, "crime_family"].value_counts(normalize=True).reindex(fams)).tolist()}
    for name, keep, with_context in [("context_mo", studied, True), ("mo_all", studied, False),
                                     ("cleaned_mo", kept, False)]:
        f_tr, f_te = mo_frame(X, codes, keep, tr), mo_frame(X, codes, keep, te)
        if with_context:
            f_tr = pd.concat([ctx.iloc[tr].reset_index(drop=True), f_tr], axis=1)
            f_te = pd.concat([ctx.iloc[te].reset_index(drop=True), f_te], axis=1)
        model = classify.fit_trees(f_tr, y[tr])
        pred = model.predict(f_te)
        out[name] = classify.scores(y[te], pred, fams)
    # pred and f_te are now the cleaned model's. Records left with no code all look the same to it: one guess.
    empty = f_te.to_numpy().sum(axis=1) == 0
    out["empty_after_cleaning"] = {
        "share": float(empty.mean()),
        "by_family": pd.Series(empty).groupby(y[te]).mean().reindex(fams).round(4).to_dict(),
        "predicted_as": pd.Series(pred[empty]).value_counts(normalize=True).round(4).to_dict(),
        # Recall among records that keep at least one cleaned code: what the remaining codes separate.
        "recall_coded": pd.Series(pred[~empty] == y[te][~empty]).groupby(y[te][~empty]).mean()
                          .reindex(fams).round(4).to_dict()}
    return out


def grid_section(df, X, codes, stats) -> pd.DataFrame:
    """Cleaned-MO classifier at each pair of thresholds (smaller samples, same records as M2)."""
    m2_rows = (~df["mo_blank"] & (df["crime_family"] != "Vehicle theft")).to_numpy()
    train, test = F.split(df)
    tr, te = F.sample(train & m2_rows, N_GRID_TRAIN, seed=3), F.sample(test & m2_rows, N_GRID_TEST, seed=4)
    y = df["crime_family"].astype(str).to_numpy()
    rows = []
    for p in GRID_PURITY:
        for f in GRID_FREQUENCY:
            keep = F.kept_codes(stats, p, f)
            removed = F.removed_codes(stats, p, f)
            model = classify.fit_trees(mo_frame(X, codes, keep, tr), y[tr])
            pred = model.predict(mo_frame(X, codes, keep, te))
            rows.append({"purity": p, "frequency": f, "kept": len(keep), "definitional": len(removed["definitional"]),
                         "generic": len(removed["generic"]),
                         "accuracy": float((pred == y[te]).mean()),
                         "macro_f1": float(f1_score(y[te], pred, average="macro"))})
    return pd.DataFrame(rows)


def rules_section(df, X, codes, studied, kept) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    m2_rows = np.flatnonzero((~df["mo_blank"] & (df["crime_family"] != "Vehicle theft")).to_numpy())
    rows = np.sort(np.random.default_rng(paths.SEED).choice(m2_rows, min(N_RULE_BASKETS, len(m2_rows)), replace=False))
    family = df["crime_family"].astype(str).iloc[rows]
    before = rules.mine(rules.basket_frame(X[rows], codes, studied, family))
    after = rules.mine(rules.basket_frame(X[rows], codes, kept, family))
    return ({"baskets": int(len(rows)), "min_support": rules.MIN_SUPPORT, "min_lift": rules.MIN_LIFT,
             "before": rules.rule_summary(before), "after": rules.rule_summary(after)}, before, after)


def idtheft_section(df, X, codes, names) -> tuple[dict, pd.DataFrame]:
    """W1's start-of-month identity-theft stream: MO codes on prompt reports dated days 1-3 against 4-28,
    inside W1's peak segment."""
    segments = json.loads(W1_RESULTS.read_text())["changepoints"]["idtheft_days_1_3_share"]["segments"]
    core = [s for s in segments if s["start"] < paths.CORE_END]
    peak = max(core, key=lambda s: s["mean"])
    start, end = pd.Timestamp(peak["start"]), pd.Timestamp(peak["end"]) + pd.offsets.MonthEnd(0)
    day = df["date_occ"].dt.day
    base = ((df["crime_family"] == "Identity theft & fraud") & (df["delay_days"] <= 1)
            & df["date_occ"].between(start, end)).to_numpy()
    groups = {"days_1_3": base & day.between(1, 3).to_numpy(), "days_4_28": base & day.between(4, 28).to_numpy()}
    months = (end.year - start.year) * 12 + end.month - start.month + 1
    out = {"window": [start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")],
           "window_label": f"{start:%b %Y}-{end:%b %Y}", "w1_segment_mean": peak["mean"], "months": months}
    shares = {}
    for name, mask in groups.items():
        coded = mask & ~df["mo_blank"].to_numpy()
        out[name] = {"records": int(mask.sum()), "mo_blank_share": float(df.loc[mask, "mo_blank"].mean()),
                     "per_day": float(mask.sum() / ((3 if name == "days_1_3" else 25) * months))}
        shares[name] = np.asarray(X[coded].mean(axis=0)).ravel()
    sig = pd.DataFrame({"code": codes, "share_days_1_3": shares["days_1_3"], "share_days_4_28": shares["days_4_28"]})
    sig["difference"] = sig["share_days_1_3"] - sig["share_days_4_28"]
    sig["description"] = sig["code"].map(names)
    sig = sig[(sig["share_days_1_3"] >= 0.02) | (sig["share_days_4_28"] >= 0.02)]
    sig = sig.reindex(sig["difference"].abs().sort_values(ascending=False).index).reset_index(drop=True)
    out["top"] = sig.head(8).to_dict(orient="records")
    return out, sig


def cross_family(counts: pd.DataFrame, names: pd.Series, family_shares: pd.Series) -> list[dict]:
    """Common kept codes whose records are spread most evenly over the families (normalised entropy).

    Lift uses each family's share of the M2 records (r["m2"]["family_shares"]), the same baseline as Fig. 22.
    """
    share = counts.sum(axis=1) / counts.to_numpy().sum()
    p = counts.div(counts.sum(axis=1), axis=0)
    with np.errstate(divide="ignore", invalid="ignore"):
        entropy = -(p * np.log(p.where(p > 0))).sum(axis=1) / np.log(counts.shape[1])
    lift = p / family_shares.reindex(counts.columns)
    common = share[share >= CROSS_FAMILY_MIN_SHARE].index
    top = entropy.loc[common].sort_values(ascending=False).head(8)
    return [{"code": c, "description": names.get(c, ""), "entropy": float(top[c]), "share": float(share[c]),
             "families_over_1": int((lift.loc[c] > 1).sum()),
             "top_families": lift.loc[c].sort_values(ascending=False).head(3).round(2).to_dict()} for c in top.index]


def main() -> None:
    start = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    df = F.load(pd.read_parquet(paths.INCIDENTS_PARQUET, columns=F.COLUMNS))
    assert set(df["crime_family"].astype(str)) == set(FAMILIES)
    names = data.mo_lookup()
    X, codes = F.baskets(df["mocodes"])
    coded = ~df["mo_blank"].to_numpy()

    stats = F.code_stats(X, codes, df["crime_family"].astype(str), coded)
    studied_stats = stats[stats["records"] >= F.MIN_CODE_RECORDS].sort_values("records", ascending=False)
    studied = list(studied_stats["code"])
    studied_stats.assign(description=studied_stats["code"].map(names)).to_csv(OUT / "code_stats.csv", index=False)
    removed = F.removed_codes(stats, PURITY, FREQUENCY)
    kept = F.kept_codes(stats, PURITY, FREQUENCY)

    m2_rows = coded & (df["crime_family"] != "Vehicle theft").to_numpy()
    family_onehot = pd.get_dummies(df.loc[m2_rows, "crime_family"].astype(str)).astype(np.int32)
    counts = pd.DataFrame((X[m2_rows][:, [codes.index(c) for c in studied]].T @ family_onehot.to_numpy()),
                          index=pd.Index(studied, name="code"), columns=family_onehot.columns)
    counts.to_csv(OUT / "code_family_counts.csv")

    blank_cols = ["mo_blank", "age_blank", "sex_blank", "weapon_present"]
    rates = df.groupby(df["crime_family"].astype(str))[blank_cols].mean()
    rates.to_csv(OUT / "blank_rates.csv")
    unknown = [c for c in codes if c not in names.index]
    in_lookup_share = float(X[:, [codes.index(c) for c in unknown]].sum() / X.sum()) if unknown else 0.0

    results = {
        "families": FAMILIES,
        "data": {"records": int(len(df)), "coded_share": float(coded.mean()), "codes_distinct": len(codes),
                 "codes_studied": len(studied), "codes_not_in_lookup": unknown,
                 "uses_not_in_lookup_share": in_lookup_share,
                 "vehicle_theft_share_of_blank_mo": float((df.loc[~coded, "crime_family"] == "Vehicle theft").mean())},
        "blanks": {"rates": rates.to_dict(orient="index"),
                   "cramers_v": {c: F.cramers_v(df[c], df["crime_family"].astype(str)) for c in blank_cols}},
        "cleaning": {"purity": PURITY, "frequency": FREQUENCY, "min_code_records": F.MIN_CODE_RECORDS,
                     "definitional": sorted(removed["definitional"]), "generic": sorted(removed["generic"]),
                     "kept": kept,
                     "top_definitional": studied_stats[studied_stats["code"].isin(removed["definitional"])]
                     .head(20).assign(description=lambda d: d["code"].map(names))
                     [["code", "description", "records", "purity", "top_family"]].to_dict(orient="records"),
                     "generic_detail": studied_stats[studied_stats["code"].isin(removed["generic"])]
                     .assign(description=lambda d: d["code"].map(names))
                     [["code", "description", "records", "frequency", "purity"]].to_dict(orient="records")},
    }

    train, test = F.split(df)
    tr, te = F.sample(train, N_TRAIN), F.sample(test, N_TEST, seed=1)
    y = df["crime_family"].astype(str).to_numpy()
    results["split"] = {"train": int(len(tr)), "test": int(len(te)), "train_years": list(F.TRAIN_YEARS),
                        "test_year": F.TEST_YEAR}
    ladder, fitted = ladder_section(df, X, codes, studied, tr, te, y)
    results["ladder"] = ladder
    results["m1"], importance = m1_section(fitted, y, tr, te)
    importance.to_csv(OUT / "importance.csv", index=False)
    print(f"  iteration 1 done at {time.time() - start:.0f} s")

    results["m2"] = m2_section(df, X, codes, studied, kept)
    grid = grid_section(df, X, codes, stats)
    grid.to_csv(OUT / "threshold_grid.csv", index=False)
    results["threshold_grid"] = grid.to_dict(orient="records")
    print(f"  iteration 2 models done at {time.time() - start:.0f} s")

    results["rules"], before, after = rules_section(df, X, codes, studied, kept)
    before.to_csv(OUT / "rules_before.csv", index=False)
    after.to_csv(OUT / "rules_after.csv", index=False)
    shares = pd.Series(results["m2"]["family_shares"], index=results["m2"]["families"])
    results["cross_family"] = cross_family(counts.loc[kept], names, shares)
    results["idtheft"], signature = idtheft_section(df, X, codes, names)
    signature.to_csv(OUT / "idtheft_signature.csv", index=False)

    (OUT / "results.json").write_text(json.dumps(rounded(results), indent=2))
    print_summary(results)
    export_figures()
    print(f"W3 build done in {time.time() - start:.0f} s")


def export_figures() -> None:
    written = figures.export_all(FIGURES, data)
    print(f"Exported {len(written)} W3 figures")


def print_summary(r: dict) -> None:
    print(pd.DataFrame(r["ladder"]).round(3).to_string(index=False))
    print("Cramer's V:", {k: round(v, 3) for k, v in r["blanks"]["cramers_v"].items()})
    c = r["cleaning"]
    print(f"Codes: {len(c['definitional'])} definitional, {len(c['generic'])} generic, {len(c['kept'])} kept")
    m2 = r["m2"]
    for name in ["context_mo", "mo_all", "cleaned_mo"]:
        print(f"  M2 records, {name}: accuracy {m2[name]['accuracy']:.3f}, macro F1 {m2[name]['macro_f1']:.3f}")
    print("Rules:", r["rules"]["before"], "->", r["rules"]["after"])
    print("ID-theft stream:", {k: r["idtheft"][k] for k in ["window", "days_1_3", "days_4_28"]})


if __name__ == "__main__":
    main()
