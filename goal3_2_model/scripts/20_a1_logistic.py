"""Step 20: A0 reference models and A1 elastic-net logistic hazard.

For every forecast horizon H, fits with nested leave-one-session-out:
  A0-prevalence   constant base rate
  A0-history      event history only (self-excitation)
  A1-physio       multi-scale RR features only
  A1-full         RR features + event history
  A1-level        mean RR at all windows only (best set in step 21)
  A1-level+hist   mean RR + event history

Optional argument: model names to run, e.g. `20_a1_logistic.py A1-level A1-level+hist`.

Writes, under results/a1/:
  predictions_H{H}_{model}.csv   out-of-fold risk for every decision second
  folds.json                     chosen hyperparameters and thresholds per fold
  summary_probability.csv        ranking and probability metrics
  summary_operating_points.csv   confusion matrix + event metrics per threshold rule
"""

import json
import sys

import numpy as np
import pandas as pd
from _common import setup

from src.dataset import FEATURE_SETS
from src.models.a1_logistic import make_factory
from src.models.baselines import prevalence_factory
from src.pipeline import nested_loso
from src.reporting.evaluate import evaluate_run


def main():
    cfg, sessions, physio, table, onsets, out = setup()
    out = out / "a1"
    out.mkdir(exist_ok=True)
    rng = np.random.default_rng(cfg["evaluation"]["seed"])
    a1 = cfg["a1"]
    grid = {"C": a1["C"], "l1_ratio": a1["l1_ratio"]}
    runs = [("A0-prevalence", "history", prevalence_factory, {}),
            ("A0-history", "history", make_factory(a1["max_iter"]), grid),
            ("A1-physio", "physio", make_factory(a1["max_iter"]), grid),
            ("A1-full", "physio+history", make_factory(a1["max_iter"]), grid),
            ("A1-level", "rr_level", make_factory(a1["max_iter"]), grid),
            ("A1-level+hist", "rr_level+history", make_factory(a1["max_iter"]), grid)]
    wanted = sys.argv[1:]
    if wanted:
        runs = [r for r in runs if r[0] in wanted]
    suffix = "_" + "_".join(wanted) if wanted else ""

    prob_rows, op_rows, fold_log = [], [], []
    for H in (cfg["labels"]["horizons_main_s"] if wanted else cfg["labels"]["horizons_s"]):
        for name, fs, factory, g in runs:
            cols = FEATURE_SETS[fs](cfg)
            preds, folds = nested_loso(table, cols, H, factory, g, onsets, cfg)
            preds.to_csv(out / f"predictions_H{H}_{name}.csv", index=False)
            label = {"model": name, "features": fs, "H_s": H}
            prob, ops = evaluate_run(preds, folds, onsets, H, cfg, rng, label)
            prob_rows.append(prob)
            op_rows += ops
            fold_log.append({**label, "folds": folds})
            print(f"H={H:>3}s {name:14s} AUC={prob.get('ROC_AUC', float('nan')):.3f} "
                  f"session-mean AUC={prob['ROC_AUC_mean_session']:.3f} "
                  f"PR-AUC lift={prob.get('PR_AUC_lift', float('nan')):.2f} "
                  f"Brier skill={prob['brier_skill']:+.3f}", flush=True)

    pd.DataFrame(prob_rows).to_csv(out / f"summary_probability{suffix}.csv", index=False)
    pd.DataFrame(op_rows).to_csv(out / f"summary_operating_points{suffix}.csv", index=False)
    (out / f"folds{suffix}.json").write_text(json.dumps(fold_log, indent=1, default=float))


if __name__ == "__main__":
    main()
