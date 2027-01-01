"""Make a synthetic stand-in for the HRS extract, to test the analysis end to end.

This is NOT HRS data and contains nothing from HRS. It exists so the pipeline can
be exercised (and the estimator checked against known betas) before the real
extract is ever touched, and so Kao can confirm the script runs on his machine
before pointing it at the real files.

Layout mirrors what the mapping expects: one row per person, columns per wave.

Usage: python3 -I make_synthetic_hrs.py OUTDIR [--n 6000] [--seed 20261116]
Writes OUTDIR/synthetic_wide.csv and OUTDIR/columns.synthetic.yaml
"""
import sys, os, json
import numpy as np, pandas as pd, yaml

WAVES = [2006, 2008, 2010, 2012, 2014, 2016, 2018, 2020, 2022]
# Ground truth the selftest checks for:
TRUE = {"b_inv_total": -0.35, "b_vol": 0.0, "a_inv_mastery": -0.50, "b_mastery_pil": 0.40}
TRUE["indirect"] = TRUE["a_inv_mastery"] * TRUE["b_mastery_pil"]
TRUE["b_inv_direct"] = TRUE["b_inv_total"] - TRUE["indirect"]

CODES = {"working": [1, 2], "laid_off": [3], "unemployed": [4],
         "disabled": [5], "retired": [6], "other": [7, 8]}
VOL = {"wanted": [1], "forced": [2], "partly": [3]}


def main(outdir, n=6000, seed=20261116):
    rng = np.random.default_rng(seed)
    os.makedirs(outdir, exist_ok=True)
    hh = np.repeat(np.arange(n // 2), 2)[:n]           # ~2 people per household
    d = {"pid": np.arange(n), "hhid": hh}

    # stable person traits
    base_pil = rng.normal(4.3, 0.75, n).clip(1, 6)
    base_mas = rng.normal(4.4, 0.80, n).clip(1, 6)
    base_con = rng.normal(2.8, 0.90, n).clip(1, 6)
    age0 = rng.integers(50, 64, n)
    hh_shock = rng.normal(0, 0.35, n // 2 + 1)[hh]      # household-level error

    # per-wave state
    status = {}
    for w in WAVES:
        age_w = age0 + (w - WAVES[0])
        d[f"age_{w}"] = age_w
        # who is working: younger -> more likely
        p_work = np.clip(0.92 - 0.045 * (age_w - 50), 0.05, 0.95)
        st = np.where(rng.random(n) < p_work, 1, 6)
        status[w] = st

    # choose, per person, one "transition wave" and a transition type
    ttype = rng.choice(["none", "inv", "vol", "health"], n, p=[0.55, 0.16, 0.22, 0.07])
    twave = rng.choice(WAVES[2:-2], n)
    for w in WAVES:
        st = status[w].copy()
        later = w > twave
        st = np.where(later & (ttype == "inv"),
                      rng.choice(CODES["laid_off"] + CODES["unemployed"] + CODES["retired"], n), st)
        st = np.where(later & (ttype == "vol"), 6, st)
        st = np.where(later & (ttype == "health"), 5, st)
        status[w] = st
        d[f"empstat_{w}"] = st
        vol = np.full(n, -8)                            # -8 = skipped (most people)
        retired_now = later & np.isin(st, CODES["retired"])
        vol = np.where(retired_now & (ttype == "vol"), VOL["wanted"][0], vol)
        vol = np.where(retired_now & (ttype == "inv"),
                       rng.choice(VOL["forced"] + VOL["partly"], n), vol)
        # under-reporting: 17% of forced say "wanted" (per the prereg's note)
        flip = retired_now & (ttype == "inv") & (rng.random(n) < 0.17)
        vol = np.where(flip, VOL["wanted"][0], vol)
        d[f"retvol_{w}"] = vol
        d[f"rethealth_{w}"] = np.where(later & (ttype == "health"), 1, 0)

    d["plannedage_"] = age0 + rng.integers(4, 12, n)
    for w in WAVES:
        d[f"plannedage_{w}"] = d["plannedage_"]
    del d["plannedage_"]

    # leave-behind given to a rotating random half
    groupA = (np.arange(n) % 2 == 0)
    for w in WAVES:
        eligible = groupA if (w - 2006) % 4 == 0 else ~groupA
        got = eligible & (rng.random(n) < 0.75)         # response rate
        pil = base_pil.copy()
        mas = base_mas.copy()
        con = base_con.copy()
        after = w > twave
        inv_now = after & (ttype == "inv")
        vol_now = after & (ttype == "vol")
        hl_now = after & (ttype == "health")
        # mediator moves first, then outcome takes a + direct path
        mas = mas + TRUE["a_inv_mastery"] * inv_now - 0.30 * hl_now + rng.normal(0, 0.45, n)
        dmas = mas - base_mas
        pil = (pil + TRUE["b_inv_direct"] * inv_now + TRUE["b_vol"] * vol_now
               - 0.40 * hl_now + TRUE["b_mastery_pil"] * dmas
               + hh_shock + rng.normal(0, 0.55, n))
        con = con - 0.25 * dmas + rng.normal(0, 0.5, n)
        lsat = 3.2 + 0.5 * (pil - 4.3) + rng.normal(0, 0.8, n)
        cesd = np.clip(1.4 - 0.6 * (pil - 4.3) + rng.normal(0, 1.1, n), 0, 8).round()
        for arr, stem, k, rev in ((pil, "pil", 7, {2, 5}), (mas, "mas", 5, set()),
                                  (con, "con", 5, set())):
            for j in range(k):
                raw = np.clip(np.round(arr + rng.normal(0, 0.55, n)), 1, 6)
                shown = np.where(np.isin(j, list(rev)), 7 - raw, raw)
                col = np.where(got, shown, np.nan)
                # a few item-level blanks
                col = np.where(got & (rng.random(n) < 0.04), np.nan, col)
                d[f"{stem}{j+1}_{w}"] = col
        d[f"lsat_{w}"] = np.where(got, np.round(np.clip(lsat, 1, 5)), np.nan)
        d[f"cesd_{w}"] = np.where(got, cesd, np.nan)
        d[f"lbwt_{w}"] = np.where(got, rng.uniform(0.5, 2.0, n).round(3), np.nan)

    # t0 covariates, wave-invariant ones repeated per wave for mapping simplicity
    sex = rng.integers(1, 3, n); race = rng.integers(1, 5, n); edu = rng.integers(1, 6, n)
    for w in WAVES:
        d[f"sex_{w}"] = sex
        d[f"race_{w}"] = race
        d[f"edu_{w}"] = edu
        d[f"srh_{w}"] = rng.integers(1, 6, n)
        d[f"chronic_{w}"] = rng.integers(0, 7, n)
        d[f"wealth_{w}"] = rng.lognormal(11.5, 1.2, n).round()
        d[f"married_{w}"] = (rng.random(n) < 0.62).astype(int)
        d[f"volhours_{w}"] = np.where(rng.random(n) < 0.3, rng.integers(0, 400, n), 0)
        d[f"volfreq_{w}"] = rng.integers(1, 6, n)
        d[f"friends_{w}"] = rng.integers(1, 7, n)
        d[f"relig_{w}"] = rng.integers(1, 6, n)

    df = pd.DataFrame(d)
    csv = os.path.join(outdir, "synthetic_wide.csv")
    df.to_csv(csv, index=False)

    m = yaml.safe_load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                         "columns.template.yaml")))
    m["files"] = {"rand": csv, "leave_behind": csv, "per_wave": False}
    m["ids"] = {"person": "pid", "household": "hhid"}
    per = lambda stem: {w: f"{stem}_{w}" for w in WAVES}
    items = lambda stem, k: {w: [f"{stem}{j+1}_{w}" for j in range(k)] for w in WAVES}
    m["scales"]["pil"].update({"items": items("pil", 7), "reverse": [2, 5]})
    m["scales"]["mastery"].update({"items": items("mas", 5), "reverse": []})
    m["scales"]["constraints"].update({"items": items("con", 5), "reverse": []})
    m["scales"]["life_satisfaction"].update({"items": {w: [f"lsat_{w}"] for w in WAVES},
                                             "reverse": [], "range": [1, 5]})
    m["cesd"] = per("cesd")
    m["exposure"].update({
        "employment_status": per("empstat"), "employment_codes": CODES,
        "retire_volition": per("retvol"), "retire_volition_codes": VOL,
        "retire_reason_health": per("rethealth"), "planned_retire_age": per("plannedage"),
        "actual_retire_age": {}})
    m["covariates"].update({
        "age": per("age"), "sex": per("sex"), "race_ethnicity": per("race"),
        "education": per("edu"), "self_rated_health": per("srh"),
        "chronic_count": per("chronic"), "wealth": per("wealth"), "married": per("married"),
        "volunteer_hours": per("volhours"), "volunteer_freq": per("volfreq"),
        "friends_inperson": per("friends"), "religious_attend": per("relig"),
        "lb_weight": per("lbwt")})
    ypath = os.path.join(outdir, "columns.synthetic.yaml")
    yaml.safe_dump(m, open(ypath, "w"), allow_unicode=True, sort_keys=False)
    print(json.dumps({"rows": len(df), "cols": df.shape[1], "csv": csv, "mapping": ypath,
                      "true": TRUE}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    a = sys.argv[1:]
    out = a[0] if a else "/tmp/hrs_synth"
    n = int(a[a.index("--n") + 1]) if "--n" in a else 6000
    seed = int(a[a.index("--seed") + 1]) if "--seed" in a else 20261116
    main(out, n, seed)
