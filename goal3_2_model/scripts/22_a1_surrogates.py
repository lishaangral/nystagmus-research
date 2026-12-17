"""Step 22: event-time surrogate test for A1 (D17).

For each surrogate, every session's verified events are shifted together by
one random offset (wrapping around the recording), the history features and
labels are rebuilt from the shifted events, and the full nested pipeline is
refitted. Clustering is preserved exactly; only the alignment between events
and physiology is destroyed.

p-value = (1 + #surrogates scoring >= real) / (1 + n_surrogates).

Writes results/a1/surrogates/H{H}_{features}.csv per configuration (skipped if present)
and results/a1/surrogates.csv combining them.
"""

import numpy as np
import pandas as pd
from _common import setup

from src.dataset import FEATURE_SETS, build_table
from src.evaluation.sample_metrics import probability_metrics
from src.evaluation.surrogates import shifted_events
from src.models.a1_logistic import make_factory
from src.pipeline import nested_loso

H_LIST = [10, 30]
MODELS = ["rr_level", "rr_level+history"]


def mean_session_auc(preds):
    return float(np.mean([probability_metrics(g.y.values, g.p.values)["ROC_AUC"]
                          for _, g in preds.groupby("session") if 0 < g.y.sum() < len(g)]))


def main():
    cfg, sessions, physio, table, onsets, out = setup()
    out = out / "a1"
    out.mkdir(exist_ok=True)
    a1 = cfg["a1"]
    grid = {"C": a1["C"], "l1_ratio": a1["l1_ratio"]}
    factory = make_factory(a1["max_iter"])
    n = cfg["evaluation"]["n_model_surrogates"]
    rng = np.random.default_rng(cfg["evaluation"]["seed"] + 22)

    sdir = out / "surrogates"
    sdir.mkdir(exist_ok=True)
    for H in H_LIST:
        for fs in MODELS:
            f = sdir / f"H{H}_{fs}.csv"
            if f.exists():
                continue
            cols = FEATURE_SETS[fs](cfg)
            real = mean_session_auc(nested_loso(table, cols, H, factory, grid, onsets, cfg,
                                                with_thresholds=False)[0])
            surr = []
            for k in range(n):
                ev = {s.sid: shifted_events(s, rng) for s in sessions}
                tab = build_table(sessions, cfg, physio, events_override=ev)
                ons = {sid: e.start.values for sid, e in ev.items()}
                surr.append(mean_session_auc(nested_loso(tab, cols, H, factory, grid, ons, cfg,
                                                         with_thresholds=False)[0]))
            surr = np.array(surr)
            p = (1 + np.sum(surr >= real)) / (1 + n)
            row = ({"H_s": H, "features": fs, "real_mean_session_AUC": real,
                         "surrogate_mean": surr.mean(), "surrogate_95th": np.percentile(surr, 95),
                         "surrogate_max": surr.max(), "n_surrogates": n, "p_value": p})
            pd.DataFrame([row]).to_csv(f, index=False)
            print(f"H={H:>3}s {fs:15s} real={real:.3f} surrogate mean={surr.mean():.3f} "
                  f"95th={np.percentile(surr, 95):.3f} p={p:.3f}", flush=True)
    pd.concat([pd.read_csv(x) for x in sorted(sdir.glob("*.csv"))]).to_csv(out / "surrogates.csv", index=False)


if __name__ == "__main__":
    main()
