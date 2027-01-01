"""Estimation helpers for the HRS Stage-2 analysis. pandas + numpy only.

Why not statsmodels: the analysis runs on Kao's own machine (HRS data may not
leave it), so the fewer things he has to install, the better. OLS with
cluster-robust (CR1) standard errors and a paired bootstrap are short enough to
write directly, and `--selftest` checks them against data with known betas.

Nothing here reads or writes data files; see analyze_hrs_stage2.py.
"""
import numpy as np


def ols(y, X):
    """Least squares. Returns (beta, resid, XtX_inv). X must include a constant."""
    XtX_inv = np.linalg.pinv(X.T @ X)
    beta = XtX_inv @ (X.T @ y)
    return beta, y - X @ beta, XtX_inv


def cluster_se(X, resid, XtX_inv, groups):
    """CR1 cluster-robust standard errors, clustered on `groups`.

    meat = sum_g (X_g' u_g)(X_g' u_g)'  with the usual small-sample scaling
    c = G/(G-1) * (N-1)/(N-K). With one observation per cluster this reduces to
    HC1, which is what --selftest checks.
    """
    n, k = X.shape
    uniq = np.unique(groups)
    G = uniq.size
    meat = np.zeros((k, k))
    Xu = X * resid[:, None]
    order = np.argsort(groups, kind="stable")
    gs = groups[order]
    Xu = Xu[order]
    edges = np.flatnonzero(np.r_[True, gs[1:] != gs[:-1], True])
    for a, b in zip(edges[:-1], edges[1:]):
        s = Xu[a:b].sum(axis=0)
        meat += np.outer(s, s)
    c = (G / (G - 1.0)) * ((n - 1.0) / (n - k)) if G > 1 else 1.0
    V = c * (XtX_inv @ meat @ XtX_inv)
    return np.sqrt(np.clip(np.diag(V), 0, None)), V


def normal_p(z):
    """Two-sided p from a standard normal, via erf. Avoids needing scipy."""
    from math import erf, sqrt
    return float(2.0 * (1.0 - 0.5 * (1.0 + erf(abs(z) / sqrt(2.0)))))


def holm(pvals):
    """Holm-Bonferroni adjusted p-values, order preserved."""
    p = np.asarray(pvals, dtype=float)
    m = p.size
    order = np.argsort(p)
    adj = np.empty(m)
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, (m - rank) * p[i])
        adj[i] = min(run, 1.0)
    return adj


def fit(y, X, groups, names):
    """OLS + cluster-robust SEs -> list of dicts, one per coefficient."""
    beta, resid, XtX_inv = ols(y, X)
    se, _ = cluster_se(X, resid, XtX_inv, groups)
    out = []
    for i, nm in enumerate(names):
        z = beta[i] / se[i] if se[i] > 0 else np.nan
        out.append({"term": nm, "beta": float(beta[i]), "se": float(se[i]),
                    "z": float(z), "p": normal_p(z) if se[i] > 0 else float("nan"),
                    "ci_lo": float(beta[i] - 1.959963985 * se[i]),
                    "ci_hi": float(beta[i] + 1.959963985 * se[i]),
                    "ci90_lo": float(beta[i] - 1.644853627 * se[i]),
                    "ci90_hi": float(beta[i] + 1.644853627 * se[i])})
    return out, beta, resid


def boot_indirect(df_idx, build, n_boot, rng, cluster_ids):
    """Cluster bootstrap of an indirect effect.

    `build(idx)` must return (a, b) for the resampled rows: a = exposure -> mediator,
    b = mediator -> outcome (mediator and exposure both in the outcome model).
    Resampling is by cluster, to match the clustered SEs.
    """
    uniq = np.unique(cluster_ids)
    by = {g: np.flatnonzero(cluster_ids == g) for g in uniq}
    vals = []
    for _ in range(n_boot):
        pick = rng.choice(uniq, size=uniq.size, replace=True)
        idx = np.concatenate([by[g] for g in pick])
        try:
            a, b = build(idx)
        except Exception:
            continue
        if a is not None and b is not None and np.isfinite(a) and np.isfinite(b):
            vals.append(a * b)
    v = np.asarray(vals, dtype=float)
    if v.size < 100:
        return None
    return {"n_ok": int(v.size), "point": float(np.median(v)),
            "ci_lo": float(np.percentile(v, 2.5)),
            "ci_hi": float(np.percentile(v, 97.5))}
