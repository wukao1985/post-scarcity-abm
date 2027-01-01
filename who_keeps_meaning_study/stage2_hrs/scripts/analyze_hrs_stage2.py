"""Stage-2 HRS analysis — runs on Kao's own machine. See ../PREREGISTRATION_DRAFT.md.

The HRS conditions of use forbid transferring the data to third parties, so the
data never leaves his machine: this script reads it locally and prints only
aggregates. It writes no row-level output anywhere.

Two modes, on purpose:
  (default)   counts only. Transitions per exposure group, missingness, power.
              Outcome estimates are refused. This is what the freeze needs:
              "冻结前只看 codebook 和转换人数，不看任何结局分布".
  --unblind   outcome estimates. Use only after the prereg is frozen and tagged.

Usage:
  python3 -I analyze_hrs_stage2.py --map columns.yaml                # counts
  python3 -I analyze_hrs_stage2.py --map columns.yaml --unblind      # estimates
  python3 -I analyze_hrs_stage2.py --selftest                        # synthetic check
Needs: pandas, numpy, pyyaml. (No statsmodels/scipy: see hrsfit.py.)
"""
import sys, os, json, hashlib, subprocess
import numpy as np, pandas as pd, yaml

# Run with -I (isolated) because this reads data files; -I drops the script's own
# directory from sys.path, so put it back explicitly for the sibling import.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hrsfit

SEED = 20261116
N_BOOT = 2000


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def need(mapping, missing, path, val):
    if not val:
        missing.append(path)
    return val


def validate(m):
    """Every codebook-dependent slot must be filled. Name what is not."""
    miss = []
    need(m, miss, "files.rand", m.get("files", {}).get("rand"))
    need(m, miss, "ids.person", m.get("ids", {}).get("person"))
    need(m, miss, "ids.household", m.get("ids", {}).get("household"))
    for s in ("pil", "mastery", "constraints"):
        need(m, miss, f"scales.{s}.items", m["scales"][s].get("items"))
        if not m["scales"][s].get("range"):
            miss.append(f"scales.{s}.range")
    if not m["scales"]["pil"].get("reverse"):
        miss.append("scales.pil.reverse  (哪几题反向，codebook 里查；确认无反向题就填 [] 并在此处注明)")
    ex = m["exposure"]
    need(m, miss, "exposure.employment_status", ex.get("employment_status"))
    for k in ("working", "retired"):
        if not ex.get("employment_codes", {}).get(k):
            miss.append(f"exposure.employment_codes.{k}")
    need(m, miss, "exposure.retire_volition", ex.get("retire_volition"))
    for k in ("wanted", "forced", "partly"):
        if not ex.get("retire_volition_codes", {}).get(k):
            miss.append(f"exposure.retire_volition_codes.{k}")
    for k in ("age", "sex", "education", "self_rated_health", "wealth"):
        need(m, miss, f"covariates.{k}", m["covariates"].get(k))
    return miss


def score(df, spec, wave, suffix):
    """Mean of a scale's items after reversing, honouring min_answered."""
    cols = spec["items"].get(wave) or spec["items"].get(str(wave))
    if not cols:
        return None
    present = [c for c in cols if c in df.columns]
    if not present:
        return None
    X = df[present].apply(pd.to_numeric, errors="coerce")
    lo, hi = (spec["range"] + [None, None])[:2]
    rev = set(spec.get("reverse") or [])
    if rev and lo is not None and hi is not None:
        for j, c in enumerate(present):
            if j in rev:
                X[c] = (lo + hi) - X[c]
    if lo is not None and hi is not None:
        X = X.mask((X < lo) | (X > hi))
    n_ans = X.notna().sum(axis=1)
    mean = X.mean(axis=1)
    return mean.where(n_ans >= int(spec.get("min_answered", 1)))


def read_any(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".csv", ".txt"):
        return pd.read_csv(path, low_memory=False)
    if ext in (".dta",):
        return pd.read_stata(path, convert_categoricals=False)
    if ext in (".sav", ".por"):
        raise SystemExit("SPSS 文件请先在本机转成 .dta 或 .csv（pandas 读不了 .sav）")
    if ext in (".parquet",):
        return pd.read_parquet(path)
    raise SystemExit(f"不认识的文件类型：{ext}")


def build_person_wave(m):
    """One row per person-wave, with the analytic variables named uniformly."""
    df = read_any(m["files"]["rand"])
    lb = df if (m["files"].get("leave_behind") in (None, "", m["files"]["rand"])) \
        else read_any(m["files"]["leave_behind"])
    if lb is not df:
        df = df.merge(lb, on=m["ids"]["person"], how="outer", suffixes=("", "_lb"))
    pid, hhid = m["ids"]["person"], m["ids"]["household"]
    rows = []
    for w in m["waves"]:
        g = lambda key: (m["covariates"].get(key) or {}).get(w) \
            or (m["covariates"].get(key) or {}).get(str(w))
        e = lambda key: (m["exposure"].get(key) or {}).get(w) \
            or (m["exposure"].get(key) or {}).get(str(w))
        d = pd.DataFrame({pid: df[pid], hhid: df[hhid]})
        d["wave"] = w
        d["pil"] = score(df, m["scales"]["pil"], w, "")
        sens = dict(m["scales"]["pil"]);  sens["min_answered"] = m["scales"]["pil"].get("min_answered_sensitivity", 5)
        d["pil_sens"] = score(df, sens, w, "")
        d["mastery"] = score(df, m["scales"]["mastery"], w, "")
        d["constraints"] = score(df, m["scales"]["constraints"], w, "")
        d["lsat"] = score(df, m["scales"]["life_satisfaction"], w, "") \
            if m["scales"]["life_satisfaction"].get("items") else np.nan
        cc = (m.get("cesd") or {}).get(w) or (m.get("cesd") or {}).get(str(w))
        d["cesd"] = pd.to_numeric(df[cc], errors="coerce") if cc in df.columns else np.nan
        st = e("employment_status")
        d["empstat"] = pd.to_numeric(df[st], errors="coerce") if st in df.columns else np.nan
        rv = e("retire_volition")
        d["retvol"] = pd.to_numeric(df[rv], errors="coerce") if rv in df.columns else np.nan
        rh = e("retire_reason_health")
        d["ret_health"] = pd.to_numeric(df[rh], errors="coerce") if rh in df.columns else 0
        pa = e("planned_retire_age")
        d["planned_age"] = pd.to_numeric(df[pa], errors="coerce") if pa in df.columns else np.nan
        for key, nm in (("age", "age"), ("sex", "sex"), ("race_ethnicity", "race"),
                        ("education", "edu"), ("self_rated_health", "srh"),
                        ("chronic_count", "chronic"), ("wealth", "wealth"),
                        ("married", "married"), ("volunteer_hours", "volhours"),
                        ("volunteer_freq", "volfreq"), ("friends_inperson", "friends"),
                        ("religious_attend", "relig"), ("lb_weight", "lbwt")):
            c = g(key)
            d[nm] = pd.to_numeric(df[c], errors="coerce") if c in df.columns else np.nan
        rows.append(d)
    pw = pd.concat(rows, ignore_index=True)
    return pw.rename(columns={pid: "pid", hhid: "hhid"})


def make_pairs(pw, m):
    """Adjacent leave-behind observations, gap_years apart, t0 working and aged 50-66."""
    gap = int(m["sample"]["gap_years"])
    codes = m["exposure"]["employment_codes"]
    work = set(codes.get("working") or [])
    lay = set(codes.get("laid_off") or []) | set(codes.get("unemployed") or [])
    dis = set(codes.get("disabled") or [])
    ret = set(codes.get("retired") or [])
    vc = m["exposure"]["retire_volition_codes"]
    has_pil = pw[pw.pil.notna()].copy()
    a = has_pil.rename(columns=lambda c: c + "_0" if c not in ("pid", "hhid") else c)
    b = has_pil.rename(columns=lambda c: c + "_1" if c not in ("pid", "hhid") else c)
    p = a.merge(b, on=["pid", "hhid"])
    p = p[p.wave_1 - p.wave_0 == gap].copy()
    p = p[p.empstat_0.isin(work)]
    p = p[(p.age_0 >= m["sample"]["t0_age_min"]) & (p.age_0 <= m["sample"]["t0_age_max"])]

    # any laid-off / unemployed spell in a wave strictly between t0 and t1
    mid = pw[["pid", "wave", "empstat"]].copy()
    spell = mid[mid.empstat.isin(lay)].groupby("pid").wave.apply(list).to_dict()
    def had_spell(r):
        for w in spell.get(r.pid, []):
            if r.wave_0 < w <= r.wave_1:
                return True
        return False
    p["mid_spell"] = p.apply(had_spell, axis=1) if len(p) else False

    not_working = ~p.empstat_1.isin(work)
    forced = p.retvol_1.isin(vc.get("forced") or []) | p.retvol_1.isin(vc.get("partly") or [])
    wanted = p.retvol_1.isin(vc.get("wanted") or [])
    health_exit = p.empstat_1.isin(dis) | (p.ret_health_1 == 1)

    p["HEALTH"] = (not_working & health_exit).astype(int)
    p["INV"] = (not_working & ~health_exit & (p.mid_spell | forced)).astype(int)
    p["VOL"] = (not_working & ~health_exit & wanted & ~p.mid_spell).astype(int)
    early = p.planned_age_0.notna() & (p.age_1 < p.planned_age_0)
    p["INV_wide"] = (p.INV.astype(bool) | (not_working & ~health_exit & early)).astype(int)
    p["STILL"] = p.empstat_1.isin(work).astype(int)
    p["retvol_missing"] = p.retvol_1.isna() | (p.retvol_1 < 0)
    p["era"] = np.where(p.wave_0 >= m["era_break"], "2016+", "2006-2014")
    p["covid"] = p.wave_1.isin(m["covid_waves"])
    return p


def counts_report(p, m):
    out = {"pairs_total": int(len(p)),
           "by_exposure": {k: int(p[k].sum()) for k in ("INV", "INV_wide", "VOL", "HEALTH", "STILL")},
           "by_era": {k: int(v) for k, v in p.era.value_counts().items()},
           "covid_pairs": int(p.covid.sum()),
           "retvol_missing_share": round(float(p.retvol_missing.mean()), 4) if len(p) else None,
           "inv_by_era": {k: int(v) for k, v in p[p.INV == 1].era.value_counts().items()},
           "moderator_cells": {}}
    for nm, col, rule in (("volunteer>=100h", "volhours_0", lambda s: s >= 100),
                          ("friends_weekly", "friends_0", lambda s: s >= 5),
                          ("married", "married_0", lambda s: s == 1)):
        if col in p.columns and p[col].notna().any():
            cell = int(((p.INV == 1) & rule(p[col])).sum())
            out["moderator_cells"][nm] = cell
    n_inv = out["by_exposure"]["INV"]
    out["power"] = {
        "note": "MDE at SD(dPIL)=1 after standardisation, two-sided alpha .05, power .80",
        "mde_sd": round(2.802 * np.sqrt(1.0 / max(n_inv, 1) + 1.0 / max(out['by_exposure']['STILL'], 1)), 3)
        if n_inv else None,
        "H1_downgraded_to_exploratory": bool(n_inv < 100),
        "moderators_underpowered": {k: bool(v < 30) for k, v in out["moderator_cells"].items()},
    }
    return out


def design(p, extra=()):
    """Covariate matrix per the prereg: age, age^2, sex, race, edu, srh, chronic, wealth
    quintile, t0 PIL, wave dummies. Categoricals as dummies, first level dropped."""
    X = pd.DataFrame(index=p.index)
    X["const"] = 1.0
    X["age"] = p.age_0
    X["age2"] = p.age_0 ** 2
    for c in ("srh_0", "chronic_0", "pil_0"):
        if c in p.columns:
            X[c] = p[c]
    if "wealth_0" in p.columns and p.wealth_0.notna().any():
        X["wealth_q"] = pd.qcut(p.wealth_0.rank(method="first"), 5, labels=False, duplicates="drop")
    for c in ("sex_0", "race_0", "edu_0"):
        if c in p.columns and p[c].notna().any():
            dd = pd.get_dummies(p[c].astype("Int64"), prefix=c, drop_first=True, dtype=float)
            X = X.join(dd)
    wd = pd.get_dummies(p.wave_0, prefix="w", drop_first=True, dtype=float)
    X = X.join(wd)
    for nm, series in extra:
        X[nm] = series
    return X


def estimate(p, m, outcome="pil", exposure="INV", extra=()):
    sub = p[(p[exposure] == 1) | (p.STILL == 1) | (p.VOL == 1) | (p.HEALTH == 1)].copy()
    y0, y1 = f"{outcome}_0", f"{outcome}_1"
    sub = sub[sub[y0].notna() & sub[y1].notna()]
    if len(sub) < 50:
        return None
    sd0 = sub[y0].std(ddof=1)
    dy = (sub[y1] - sub[y0]) / (sd0 if sd0 and np.isfinite(sd0) else 1.0)
    cols = [(exposure, sub[exposure].astype(float)), ("VOL", sub.VOL.astype(float)),
            ("HEALTH", sub.HEALTH.astype(float))]
    X = design(sub, extra=cols + list(extra))
    X = X.loc[:, X.notna().all() & (X.std(ddof=0) > 0) | (X.columns == "const")]
    keep = X.notna().all(axis=1) & dy.notna()
    Xm = X[keep].to_numpy(dtype=float)
    ym = dy[keep].to_numpy(dtype=float)
    gm = sub.loc[keep, "hhid"].to_numpy()
    res, beta, _ = hrsfit.fit(ym, Xm, gm, list(X.columns))
    by = {r["term"]: r for r in res}
    return {"n": int(keep.sum()), "sd_t0": float(sd0), "terms": by,
            "_mat": (ym, Xm, gm, list(X.columns)), "_sub": sub[keep]}


def mediation(p, m, rng):
    """H3: INV -> dMastery -> dPIL, cluster bootstrap, 2000 draws, seed 20261116."""
    sub = p[(p.INV == 1) | (p.STILL == 1)].copy()
    for c in ("pil_0", "pil_1", "mastery_0", "mastery_1"):
        if c not in sub.columns:
            return None
        sub = sub[sub[c].notna()]
    if len(sub) < 100:
        return None
    sdp = sub.pil_0.std(ddof=1) or 1.0
    sdm = sub.mastery_0.std(ddof=1) or 1.0
    sub = sub.assign(dpil=(sub.pil_1 - sub.pil_0) / sdp,
                     dmas=(sub.mastery_1 - sub.mastery_0) / sdm)
    base = design(sub, extra=[("INV", sub.INV.astype(float))])
    base = base.loc[:, base.notna().all()]
    Xa = base.to_numpy(dtype=float)
    cols = list(base.columns)
    ia = cols.index("INV")
    Xb = np.c_[Xa, sub.dmas.to_numpy(dtype=float)]

    def build(idx):
        ba, _, _ = hrsfit.ols(sub.dmas.to_numpy(dtype=float)[idx], Xa[idx])
        bb, _, _ = hrsfit.ols(sub.dpil.to_numpy(dtype=float)[idx], Xb[idx])
        return ba[ia], bb[-1]

    a_hat, b_hat = build(np.arange(len(sub)))
    bs = hrsfit.boot_indirect(None, build, N_BOOT, rng, sub.hhid.to_numpy())
    return {"n": int(len(sub)), "a_inv_to_mastery": float(a_hat),
            "b_mastery_to_pil": float(b_hat), "indirect_point": float(a_hat * b_hat),
            "bootstrap": bs}


def placebo(p, m):
    """Still working at t1, forced out only between t1 and t2: dPIL(t0->t1) should be ~0."""
    later = p[p.INV == 1][["pid", "wave_0"]].rename(columns={"wave_0": "inv_wave"})
    q = p[p.STILL == 1].merge(later, on="pid", how="inner")
    q = q[q.inv_wave > q.wave_0]
    q = q[q.pil_0.notna() & q.pil_1.notna()]
    if len(q) < 50:
        return {"n": int(len(q)), "note": "人数不足 50，不做解读"}
    sd0 = q.pil_0.std(ddof=1) or 1.0
    dy = ((q.pil_1 - q.pil_0) / sd0).to_numpy(dtype=float)
    X = np.ones((len(q), 1))
    res, _, _ = hrsfit.fit(dy, X, q.hhid.to_numpy(), ["const"])
    return {"n": int(len(q)), "mean_dPIL_sd": res[0]["beta"], "se": res[0]["se"],
            "p": res[0]["p"], "ci": [res[0]["ci_lo"], res[0]["ci_hi"]]}


def run(mapping_path, unblind):
    m = yaml.safe_load(open(mapping_path))
    miss = validate(m)
    if miss:
        print("映射还没填全，缺这些（对着 codebook 补，补完再跑）：")
        for k in miss:
            print("  -", k)
        raise SystemExit(2)
    files = {k: v for k, v in m["files"].items() if isinstance(v, str) and v and os.path.exists(v)}
    rep = {"seed": SEED, "n_boot": N_BOOT, "mode": "unblind" if unblind else "counts-only",
           "inputs": {os.path.basename(v): sha256(v) for v in set(files.values())},
           "mapping_sha256": sha256(mapping_path)}
    pw = build_person_wave(m)
    p = make_pairs(pw, m)
    rep["counts"] = counts_report(p, m)
    if not unblind:
        rep["outcomes"] = "withheld: 冻结前只数人数。冻结并打标签后再加 --unblind。"
        return rep, p, m
    rng = np.random.default_rng(SEED)
    res = {}
    main = estimate(p, m, "pil", "INV")
    if main:
        res["H1_pil_INV"] = {k: main["terms"][k] for k in ("INV", "VOL", "HEALTH") if k in main["terms"]}
        res["H1_n"] = main["n"]
        if "VOL" in main["terms"]:
            v = main["terms"]["VOL"]
            res["H2_equivalence"] = {"beta": v["beta"], "ci90_lo": v["ci90_lo"],
                                     "passes_-0.15SD": bool(v["ci90_lo"] > -0.15)}
    wide = estimate(p, m, "pil", "INV_wide")
    if wide and "INV_wide" in wide["terms"]:
        res["robust_INVwide"] = wide["terms"]["INV_wide"]
    for oc in ("cesd", "mastery", "constraints", "lsat"):
        e = estimate(p, m, oc, "INV")
        if e and "INV" in e["terms"]:
            res[f"secondary_{oc}"] = e["terms"]["INV"]
    res["H3_mediation"] = mediation(p, m, rng)
    # H4-H6 moderation, Holm-adjusted
    mods, praw = {}, []
    for nm, col, rule in (("H4_volunteer100", "volhours_0", lambda s: (s >= 100).astype(float)),
                          ("H5_friends_weekly", "friends_0", lambda s: (s >= 5).astype(float)),
                          ("H6_married", "married_0", lambda s: (s == 1).astype(float))):
        if col not in p.columns or p[col].notna().sum() < 50:
            continue
        sub = p.copy()
        mvar = rule(sub[col]).fillna(0.0)
        e = estimate(sub, m, "pil", "INV",
                     extra=[(nm + "_main", mvar), (nm + "_x", mvar * sub.INV.astype(float))])
        if e and nm + "_x" in e["terms"]:
            mods[nm] = e["terms"][nm + "_x"]
            praw.append((nm, e["terms"][nm + "_x"]["p"]))
    if praw:
        adj = hrsfit.holm([q for _, q in praw])
        for (nm, _), a in zip(praw, adj):
            mods[nm]["p_holm"] = float(a)
    res["moderation"] = mods
    h7 = estimate(p, m, "pil", "INV",
                  extra=[("dCESD", ((p.cesd_1 - p.cesd_0) / (p.cesd_0.std(ddof=1) or 1.0)).fillna(0.0))]) \
        if "cesd_0" in p.columns and p.cesd_0.notna().any() else None
    if h7 and "INV" in h7["terms"]:
        res["H7_pil_INV_controlling_dCESD"] = h7["terms"]["INV"]
    res["placebo"] = placebo(p, m)
    for era in sorted(p.era.unique()):
        e = estimate(p[p.era == era], m, "pil", "INV")
        if e and "INV" in e["terms"]:
            res[f"era_{era}"] = e["terms"]["INV"]
    e = estimate(p[~p.covid], m, "pil", "INV")
    if e and "INV" in e["terms"]:
        res["excl_covid_waves"] = e["terms"]["INV"]
    rep["outcomes"] = res
    return rep, p, m


def selftest():
    here = os.path.dirname(os.path.abspath(__file__))
    out = "/tmp/hrs_synth_selftest"
    subprocess.run([sys.executable, "-I", os.path.join(here, "make_synthetic_hrs.py"), out],
                   check=True, capture_output=True)
    rep, p, m = run(os.path.join(out, "columns.synthetic.yaml"), unblind=True)
    o = rep["outcomes"]
    truth = {"b_inv_total": -0.35, "indirect": -0.20, "b_vol": 0.0}
    got_inv = o["H1_pil_INV"]["INV"]["beta"]
    med = o.get("H3_mediation") or {}
    got_ind = med.get("indirect_point")
    got_vol = o["H1_pil_INV"]["VOL"]["beta"]
    print(json.dumps({"pairs": rep["counts"]["pairs_total"],
                      "INV_n": rep["counts"]["by_exposure"]["INV"],
                      "beta_INV": round(got_inv, 3), "true_total": truth["b_inv_total"],
                      "indirect": None if got_ind is None else round(got_ind, 3),
                      "true_indirect": truth["indirect"],
                      "beta_VOL": round(got_vol, 3), "true_VOL": truth["b_vol"],
                      "placebo_mean": None if not o.get("placebo") else
                          o["placebo"].get("mean_dPIL_sd")},
                     ensure_ascii=False, indent=2))
    ok = (got_inv < 0 and abs(got_inv - truth["b_inv_total"]) < 0.15
          and abs(got_vol) < 0.12
          and (got_ind is None or got_ind < 0))
    print("SELFTEST", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a:
        raise SystemExit(selftest())
    if "--map" not in a:
        raise SystemExit(__doc__)
    rep, _, _ = run(a[a.index("--map") + 1], unblind="--unblind" in a)
    print(json.dumps(rep, ensure_ascii=False, indent=2, default=str))
