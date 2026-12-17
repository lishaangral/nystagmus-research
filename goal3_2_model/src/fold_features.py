"""Runner for approaches whose features must be learned per outer fold (A4, A5).

The feature transform (MiniRocket biases, PCA + HMM) is fitted on the outer
training sessions only and then applied to every row, including the held-out
session. Inside that fold the usual inner loop chooses hyperparameters and
alarm thresholds (pipeline._outer_fold). The held-out session's labels are
never used, and its inputs are never used to fit the transform.
"""

from __future__ import annotations

from typing import Callable

import pandas as pd
from joblib import Parallel, delayed

from .evaluation.splits import loso
from .pipeline import _outer_fold, label_table


def run_fold_features(table: pd.DataFrame, make_fold_table: Callable, H_list, factory, grid,
                      onsets, cfg, extra_cols: list[str], n_jobs: int = 4):
    """make_fold_table(train_ids) -> (DataFrame with session, t + new feature columns, column names)."""
    sessions = list(dict.fromkeys(table.session))
    folds = list(loso(sessions))
    built = Parallel(n_jobs=n_jobs)(delayed(make_fold_table)(tr) for tr, _ in folds)
    results = {H: ([], []) for H in H_list}
    for (tr, te), (feat, cols) in zip(folds, built):
        merged = table.merge(feat, on=["session", "t"], how="left")
        for H in H_list:
            df = label_table(merged, H)
            pred, info = _outer_fold(df, cols + extra_cols, factory, grid, tr, te, onsets, H, cfg)
            results[H][0].append(pred)
            results[H][1].append(info)
    return {H: (pd.concat(p, ignore_index=True), f) for H, (p, f) in results.items()}
