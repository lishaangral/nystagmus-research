"""Nested leave-one-session-out runner shared by all supervised approaches (D15).

Outer loop: each session is the test set once.
Inner loop: leave-one-session-out over the remaining sessions. It picks the
hyperparameters by pooled out-of-fold log loss (a proper scoring rule) and the
alarm thresholds from the same out-of-fold predictions. The test session is
never seen by either choice (Varma & Simon 2006; Cawley & Talbot 2010).
"""

from __future__ import annotations

import itertools
from typing import Callable

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.metrics import log_loss

from .evaluation.event_metrics import budget_threshold
from .evaluation.sample_metrics import threshold_metrics
from .evaluation.splits import loso
from .labels import horizon_label


def label_table(table: pd.DataFrame, H: float) -> pd.DataFrame:
    y, obs = horizon_label(table.tte.values, table.t.values, table.t_end.values, H)
    out = table.assign(y=y)
    return out[obs].reset_index(drop=True)


def _fit_predict(factory, params, Xtr, ytr, Xte):
    if ytr.sum() == 0:
        return np.full(len(Xte), 0.0)
    return factory(**params).fit(Xtr, ytr).predict_proba(Xte)[:, 1]


def _oof(df, cols, factory, params, sessions):
    p = np.empty(len(df))
    for tr, te in loso(sessions):
        mtr, mte = df.session.isin(tr).values, (df.session == te).values
        p[mte] = _fit_predict(factory, params, df.loc[mtr, cols].values, df.y.values[mtr],
                              df.loc[mte, cols].values)
    return p


def _choose_thresholds(inner, oof, onsets, H, cfg):
    ec = cfg["evaluation"]
    lead = cfg["labels"]["min_lead_s"]
    oof_pred = inner[["session", "t"]].assign(p=oof)
    thr = {f"FA<={b}/h": budget_threshold(oof_pred, onsets, H, lead, b, ec["n_thresholds"])
           for b in ec["fa_budgets_per_h"]}
    f2 = [(threshold_metrics(inner.y.values, oof, q)["F2"], q)
          for q in np.unique(np.quantile(oof, np.linspace(0.5, 1.0, ec["n_thresholds"])))]
    thr["F2-optimal"] = float(max(f2)[1])
    return thr


def _outer_fold(df, cols, factory, grid, train_ids, test_id, onsets, H, cfg, with_thresholds=True):
    inner = df[df.session.isin(train_ids)].reset_index(drop=True)
    combos = [dict(zip(grid, v)) for v in itertools.product(*grid.values())] or [{}]
    best, best_loss, best_oof = None, np.inf, None
    for params in combos:
        oof = _oof(inner, cols, factory, params, train_ids)
        loss = log_loss(inner.y, np.clip(oof, 1e-6, 1 - 1e-6), labels=[0, 1])
        if loss < best_loss:
            best, best_loss, best_oof = params, loss, oof

    thr = _choose_thresholds(inner, best_oof, onsets, H, cfg) if with_thresholds else {}

    test = df[df.session == test_id]
    p = _fit_predict(factory, best, inner[cols].values, inner.y.values, test[cols].values)
    pred = test[["session", "t", "y"]].assign(p=p)
    return pred, {"test_session": test_id, "params": best, "inner_log_loss": best_loss, "thresholds": thr}


def nested_loso(table: pd.DataFrame, cols: list[str], H: float, factory: Callable, grid: dict,
                onsets: dict, cfg: dict, n_jobs: int = -1, with_thresholds: bool = True):
    """with_thresholds=False skips alarm-threshold selection (ranking-only runs,
    e.g. surrogates), which is most of the run time."""
    df = label_table(table, H)
    sessions = list(dict.fromkeys(df.session))
    res = Parallel(n_jobs=n_jobs)(delayed(_outer_fold)(df, cols, factory, grid, tr, te, onsets, H, cfg, with_thresholds)
                                  for tr, te in loso(sessions))
    preds = pd.concat([r[0] for r in res], ignore_index=True)
    return preds, [r[1] for r in res]
