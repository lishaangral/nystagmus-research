"""Step 21: do the report's signatures (Findings 2 and 3) add forecasting
information once the RR level is known? (D08)

Nested feature-set ladder, all A1 elastic-net, same folds:
  L1  mean_rr at all windows                     (RR level = heart rate)
  L2  L1 + cv_rr                                 (adds Finding 2)
  L3  L2 + rise_rr                               (adds Finding 3)
  L4  all six RR statistics                      (= A1-physio)
  S2  cv_rr alone, S3 rise_rr alone              (signatures without the level)

If CV's apparent effect comes from RR level (CV = SD / mean RR), L2 will not
improve on L1. Comparisons are paired by held-out session; the session-level
bootstrap gives a 95% interval for each difference.

Writes results/a1/signature_check.csv and signature_check_paired.csv.
"""

import numpy as np
import pandas as pd
from _common import setup

from src.evaluation.sample_metrics import probability_metrics
from src.models.a1_logistic import make_factory
from src.pipeline import nested_loso

H_LIST = [10, 30, 60]


def cols(cfg, bases):
    return [f"{b}_{W}" for W in cfg["features"]["windows_s"] for b in bases]


def per_session_auc(preds):
    return {s: probability_metrics(g.y.values, g.p.values)["ROC_AUC"]
            for s, g in preds.groupby("session") if 0 < g.y.sum() < len(g)}


def main():
    cfg, sessions, physio, table, onsets, out = setup()
    out = out / "a1"
    out.mkdir(exist_ok=True)
    a1 = cfg["a1"]
    grid = {"C": a1["C"], "l1_ratio": a1["l1_ratio"]}
    ladder = {"L1 level": ["mean_rr"], "L2 +CV (F2)": ["mean_rr", "cv_rr"],
              "L3 +rise (F3)": ["mean_rr", "cv_rr", "rise_rr"],
              "L4 all RR": ["mean_rr", "sd_rr", "cv_rr", "ln_rmssd", "slope_rr", "rise_rr"],
              "S2 CV only": ["cv_rr"], "S3 rise only": ["rise_rr"]}
    rng = np.random.default_rng(cfg["evaluation"]["seed"])
    rows, paired = [], []
    for H in H_LIST:
        auc = {}
        for name, bases in ladder.items():
            preds, _ = nested_loso(table, cols(cfg, bases), H, make_factory(a1["max_iter"]), grid, onsets, cfg,
                                     with_thresholds=False)
            auc[name] = per_session_auc(preds)
            v = np.array(list(auc[name].values()))
            rows.append({"H_s": H, "feature_set": name, "mean_session_AUC": v.mean(),
                         **{f"AUC_{k}": a for k, a in auc[name].items()}})
            print(f"H={H:>3}s {name:14s} mean within-session AUC={v.mean():.3f}", flush=True)
        for a, b in [("L2 +CV (F2)", "L1 level"), ("L3 +rise (F3)", "L2 +CV (F2)"),
                     ("L4 all RR", "L1 level"), ("S2 CV only", "L1 level")]:
            d = np.array([auc[a][s] - auc[b][s] for s in auc[b]])
            boot = [rng.choice(d, len(d)).mean() for _ in range(5000)]
            paired.append({"H_s": H, "comparison": f"{a} minus {b}", "mean_diff": d.mean(),
                           "ci_low": np.percentile(boot, 2.5), "ci_high": np.percentile(boot, 97.5),
                           "sessions_improved": int((d > 0).sum()), "sessions": len(d)})
    pd.DataFrame(rows).to_csv(out / "signature_check.csv", index=False)
    pd.DataFrame(paired).to_csv(out / "signature_check_paired.csv", index=False)
    print(pd.DataFrame(paired).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
