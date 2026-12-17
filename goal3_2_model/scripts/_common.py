"""Shared setup for the numbered scripts: import path, config, sessions, cache."""

from __future__ import annotations

import sys
from pathlib import Path

MODEL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODEL_ROOT))

from src.config import load_config          # noqa: E402
from src.data import load_all               # noqa: E402
from src.dataset import build_physio, build_table  # noqa: E402


def run_suite(runs, horizons, out, cfg, table, onsets, tag):
    """Fit each (name, feature_set, factory, grid, extra_cols) at each horizon with
    nested LOSO, evaluate it, and write predictions and summary tables to `out`."""
    import json

    import numpy as np
    import pandas as pd

    from src.dataset import FEATURE_SETS
    from src.pipeline import nested_loso
    from src.reporting.evaluate import evaluate_run

    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(cfg["evaluation"]["seed"])
    prob_rows, op_rows, fold_log = [], [], []
    for H in horizons:
        for name, fs, factory, grid, extra in runs:
            cols = FEATURE_SETS[fs](cfg) + extra
            preds, folds = nested_loso(table, cols, H, factory, grid, onsets, cfg)
            preds.to_csv(out / f"predictions_H{H}_{name}.csv", index=False)
            label = {"model": name, "features": fs, "H_s": H}
            prob, ops = evaluate_run(preds, folds, onsets, H, cfg, rng, label)
            prob_rows.append(prob)
            op_rows += ops
            fold_log.append({**label, "folds": folds})
            print(f"H={H:>3}s {name:16s} session-mean AUC={prob['ROC_AUC_mean_session']:.3f} "
                  f"pooled AUC={prob.get('ROC_AUC', float('nan')):.3f} "
                  f"Brier skill={prob['brier_skill']:+.3f}", flush=True)
    pd.DataFrame(prob_rows).to_csv(out / f"summary_probability_{tag}.csv", index=False)
    pd.DataFrame(op_rows).to_csv(out / f"summary_operating_points_{tag}.csv", index=False)
    (out / f"folds_{tag}.json").write_text(json.dumps(fold_log, indent=1, default=float))


def setup():
    cfg = load_config()
    sessions = load_all(cfg)
    physio = {s.sid: build_physio(s, cfg) for s in sessions}
    table = build_table(sessions, cfg, physio)
    onsets = {s.sid: s.events.start.values for s in sessions}
    out = Path(cfg["paths"]["results"])
    out.mkdir(parents=True, exist_ok=True)
    return cfg, sessions, physio, table, onsets, out
