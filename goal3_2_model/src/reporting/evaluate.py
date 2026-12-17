"""Turn out-of-fold predictions into the full metric set for one model run.

For every operating point (each false-alarm budget and the F2-optimal point)
the threshold was chosen inside the training folds; here it is applied to each
held-out session's own predictions and the results are pooled.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ..evaluation.event_metrics import chance_sensitivity, event_metrics
from ..evaluation.sample_metrics import probability_metrics, threshold_metrics


def evaluate_run(preds: pd.DataFrame, folds: list[dict], onsets: dict, H: float, cfg: dict,
                 rng: np.random.Generator, label: dict):
    lead = cfg["labels"]["min_lead_s"]
    n_surr = cfg["evaluation"]["n_alarm_surrogates"]
    base = probability_metrics(preds.y.values, preds.p.values)
    sessions_with_events = [s for s, g in preds.groupby("session") if g.y.sum() > 0]
    base["ROC_AUC_mean_session"] = float(np.mean([
        probability_metrics(g.y.values, g.p.values)["ROC_AUC"]
        for s, g in preds.groupby("session") if s in sessions_with_events]))
    rows = []
    for op in folds[0]["thresholds"]:
        parts = []
        for f in folds:
            g = preds[preds.session == f["test_session"]]
            parts.append(g.assign(yhat=(g.p >= f["thresholds"][op]).astype(int)))
        alarm = pd.concat(parts, ignore_index=True)
        # threshold_metrics on 0/1 scores with threshold 0.5 reproduces each fold's own cut-off
        sm = threshold_metrics(alarm.y.values, alarm.yhat.values.astype(float), 0.5)
        sm.pop("threshold")
        em = event_metrics(alarm.assign(p=alarm.yhat.astype(float)), onsets, 0.5, H, lead)
        chance = chance_sensitivity(alarm.assign(p=alarm.yhat.astype(float)), onsets, 0.5, H, lead, n_surr, rng)
        em["chance_sensitivity"] = float(np.mean(chance))
        em["sensitivity_gain_over_chance"] = em["event_sensitivity"] - em["chance_sensitivity"]
        em["p_vs_chance"] = float((1 + np.sum(chance >= em["event_sensitivity"])) / (1 + n_surr))
        rows.append({**label, "operating_point": op, **sm, **em})
    return {**label, **base}, rows
