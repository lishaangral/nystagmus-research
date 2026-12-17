"""Step 60: compare every model on identical folds and test what physiology adds.

Reads all predictions_H*.csv under results/a1, a2, a3, a1r. Writes:
  results/comparison/probability.csv     ranking + probability metrics
  results/comparison/operating_points.csv full confusion matrix + event metrics
  results/comparison/paired_tests.csv    with-RR minus without-RR, paired by
                                          held-out session (session bootstrap 95% CI)
"""

import glob
from pathlib import Path

import numpy as np
import pandas as pd
from _common import MODEL_ROOT

from src.evaluation.sample_metrics import probability_metrics

from src.config import load_config, results_glob, results_path  # noqa: E402
CFG = load_config()
R = CFG["paths"]["results"]
PAIRS = [("A1-level+day+hist", "A1-day+hist"), ("A3-level+day+hist", "A3-day+hist"),
         ("A1-level+day", "A1-day"), ("A1-level+hist", "A0-history"),
         ("A3-level+hist", "A0-history"), ("A2-level+hist", "A1-level+hist")]


def load_preds():
    out = {}
    for f in results_glob(CFG, "a*/predictions_H*_*.csv"):
        name = Path(f).stem.split("_", 2)[2]
        H = int(Path(f).stem.split("_")[1][1:])
        out[(name, H)] = pd.read_csv(f)
    return out


def session_auc(p):
    return {s: probability_metrics(g.y.values, g.p.values)["ROC_AUC"]
            for s, g in p.groupby("session") if 0 < g.y.sum() < len(g)}


def main():
    out = R / "comparison"
    out.mkdir(exist_ok=True)
    probs = pd.concat([pd.read_csv(f) for f in results_glob(CFG, "a*/summary_probability*.csv")])
    ops = pd.concat([pd.read_csv(f) for f in results_glob(CFG, "a*/summary_operating_points*.csv")])
    probs.drop_duplicates(["model", "H_s"]).to_csv(out / "probability.csv", index=False)
    ops.drop_duplicates(["model", "H_s", "operating_point"]).to_csv(out / "operating_points.csv", index=False)

    preds = load_preds()
    rng = np.random.default_rng(60)
    rows = []
    for a, b in PAIRS:
        for H in (10, 30, 60):
            if (a, H) not in preds or (b, H) not in preds:
                continue
            A, B = session_auc(preds[(a, H)]), session_auc(preds[(b, H)])
            d = np.array([A[s] - B[s] for s in A])
            boot = np.array([rng.choice(d, len(d)).mean() for _ in range(5000)])
            ea = ops[(ops.model == a) & (ops.H_s == H) & (ops.operating_point == "FA<=10/h")].iloc[0]
            eb = ops[(ops.model == b) & (ops.H_s == H) & (ops.operating_point == "FA<=10/h")].iloc[0]
            rows.append({"H_s": H, "with": a, "without": b,
                         "within_day_AUC_with": np.mean(list(A.values())),
                         "within_day_AUC_without": np.mean(list(B.values())),
                         "AUC_diff": d.mean(), "ci_low": np.percentile(boot, 2.5),
                         "ci_high": np.percentile(boot, 97.5), "days_improved": f"{(d > 0).sum()}/{len(d)}",
                         "warned_with": int(ea.warned_onsets), "warned_without": int(eb.warned_onsets),
                         "FA_h_with": ea.FA_per_h, "FA_h_without": eb.FA_per_h})
    t = pd.DataFrame(rows)
    t.to_csv(out / "paired_tests.csv", index=False)
    print(t.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
