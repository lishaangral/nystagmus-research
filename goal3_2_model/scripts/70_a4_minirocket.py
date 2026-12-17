"""Step 70: A4 MiniRocket-style features from the raw RR sequence (D25).

Input per decision second: the last 300 s of RR (1 Hz, most recent received
beat, causal within-session z-score). Transform biases fitted per outer fold
on training sessions. Learner: L2 logistic, C chosen in the inner loop.
Variants: A4-raw, A4-raw+hist. Writes results/a4/.
"""

import json

import numpy as np
import pandas as pd
from _common import setup
from src.config import results_path  # noqa: E402
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.dataset import FEATURE_SETS, session_grid
from src.features.hrv import causal_zscore
from src.fold_features import run_fold_features
from src.models.a4_minirocket import MiniRocketLite
from src.reporting.evaluate import evaluate_run

LAGS = 300


def raw_rr_lags(sessions, cfg, table):
    """Matrix of the last LAGS seconds of standardised RR for each decision row."""
    rows = []
    for s in sessions:
        b = s.beats[s.beats.keep]
        t = session_grid(s, cfg)
        avail = np.maximum.accumulate(b.received_s.values)
        idx = np.searchsorted(avail, t, side="right") - 1
        rr = np.where(idx >= 0, b.rr_ms.values[np.maximum(idx, 0)], np.nan)
        z = causal_zscore(pd.DataFrame({"z": rr}), cfg["features"]["zscore_min_periods"])["z"].fillna(0).values
        pad = np.concatenate([np.zeros(LAGS - 1), z])
        lag = np.lib.stride_tricks.sliding_window_view(pad, LAGS)   # row i = z[i-LAGS+1 .. i]
        keep = table[table.session == s.sid].t.values
        pos = np.searchsorted(t, keep)
        rows.append((s.sid, keep, lag[pos]))
    return rows


def main():
    cfg, sessions, physio, table, onsets, out = setup()
    out = results_path(cfg, "a4")
    out.mkdir(exist_ok=True)
    lags = raw_rr_lags(sessions, cfg, table)
    X_all = np.vstack([x for _, _, x in lags]).astype(np.float32)
    keys = pd.DataFrame({"session": np.concatenate([[sid] * len(t) for sid, t, _ in lags]),
                         "t": np.concatenate([t for _, t, _ in lags])})

    def make_fold_table(train_ids):
        tr = keys.session.isin(train_ids).values
        mr = MiniRocketLite(seed=cfg["evaluation"]["seed"]).fit(X_all[tr])
        F = mr.transform(X_all)
        cols = [f"mr_{i}" for i in range(F.shape[1])]
        return pd.concat([keys, pd.DataFrame(F, columns=cols)], axis=1), cols

    def factory(C):
        return make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=2000))

    grid = {"C": cfg["a4"]["C"]}
    hist = FEATURE_SETS["history"](cfg)
    rng = np.random.default_rng(cfg["evaluation"]["seed"])
    probs, ops, log = [], [], []
    for name, extra in (("A4-raw", []), ("A4-raw+hist", hist)):
        res = run_fold_features(table, make_fold_table, cfg["labels"]["horizons_main_s"], factory, grid,
                                onsets, cfg, extra, n_jobs=2)
        for H, (pred, folds) in res.items():
            pred.to_csv(out / f"predictions_H{H}_{name}.csv", index=False)
            label = {"model": name, "features": "raw_rr" + ("+history" if extra else ""), "H_s": H}
            p, o = evaluate_run(pred, folds, onsets, H, cfg, rng, label)
            probs.append(p); ops += o; log.append({**label, "folds": folds})
            print(f"H={H:>3}s {name:12s} pooled AUC={p.get('ROC_AUC', float('nan')):.3f} "
                  f"within-day AUC={p['ROC_AUC_mean_session']:.3f}", flush=True)
    pd.DataFrame(probs).to_csv(out / "summary_probability_a4.csv", index=False)
    pd.DataFrame(ops).to_csv(out / "summary_operating_points_a4.csv", index=False)
    (out / "folds_a4.json").write_text(json.dumps(log, indent=1, default=float))


if __name__ == "__main__":
    main()
