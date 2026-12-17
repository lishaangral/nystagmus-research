"""Decision-point (per-second) metrics: the full confusion matrix and every
standard score derived from it, plus ranking and probability-quality metrics
(D18, D19)."""

from __future__ import annotations

import numpy as np
import statsmodels.api as sm
from sklearn.metrics import (average_precision_score, brier_score_loss, cohen_kappa_score,
                             log_loss, matthews_corrcoef, roc_auc_score)


def _div(a, b):
    return float(a) / b if b else float("nan")


def threshold_metrics(y: np.ndarray, p: np.ndarray, thr: float) -> dict:
    yhat = p >= thr
    tp = int(np.sum(yhat & (y == 1))); fp = int(np.sum(yhat & (y == 0)))
    fn = int(np.sum(~yhat & (y == 1))); tn = int(np.sum(~yhat & (y == 0)))
    sens, spec = _div(tp, tp + fn), _div(tn, tn + fp)
    ppv, npv = _div(tp, tp + fp), _div(tn, tn + fn)

    def fbeta(beta):
        b2 = beta * beta
        return _div((1 + b2) * tp, (1 + b2) * tp + b2 * fn + fp)

    both = len(np.unique(y)) > 1 and len(np.unique(yhat)) > 1
    return {"threshold": thr, "TP": tp, "FP": fp, "TN": tn, "FN": fn,
            "accuracy": _div(tp + tn, len(y)), "balanced_accuracy": (sens + spec) / 2,
            "sensitivity": sens, "specificity": spec, "PPV": ppv, "NPV": npv,
            "F1": fbeta(1), "F2": fbeta(2),
            "MCC": float(matthews_corrcoef(y, yhat)) if both else 0.0,
            "kappa": float(cohen_kappa_score(y, yhat)) if both else 0.0}


def calibration(y: np.ndarray, p: np.ndarray) -> dict:
    """Calibration intercept (in the large) and slope (Van Calster 2019)."""
    lp = np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
    try:
        slope = sm.GLM(y, sm.add_constant(lp), family=sm.families.Binomial()).fit().params[1]
        intercept = sm.GLM(y, np.ones((len(y), 1)), family=sm.families.Binomial(), offset=lp).fit().params[0]
    except Exception:
        slope = intercept = float("nan")
    return {"cal_intercept": float(intercept), "cal_slope": float(slope)}


def probability_metrics(y: np.ndarray, p: np.ndarray) -> dict:
    prev = float(np.mean(y))
    out = {"n": int(len(y)), "positives": int(np.sum(y)), "prevalence": prev}
    if 0 < prev < 1:
        out["ROC_AUC"] = float(roc_auc_score(y, p))
        out["PR_AUC"] = float(average_precision_score(y, p))
        out["PR_AUC_lift"] = out["PR_AUC"] / prev
        out["log_loss"] = float(log_loss(y, np.clip(p, 1e-6, 1 - 1e-6)))
    out["brier"] = float(brier_score_loss(y, p))
    ref = prev * (1 - prev)
    out["brier_skill"] = 1 - out["brier"] / ref if ref else float("nan")
    if 0 < prev < 1:
        out.update(calibration(y, p))
    return out


def net_benefit(y: np.ndarray, p: np.ndarray, thresholds: np.ndarray) -> list[dict]:
    """Decision-curve net benefit for model, treat-all and treat-none (Vickers & Elkin 2006)."""
    n, prev, rows = len(y), float(np.mean(y)), []
    for pt in thresholds:
        w = pt / (1 - pt)
        yhat = p >= pt
        tp = np.sum(yhat & (y == 1)); fp = np.sum(yhat & (y == 0))
        rows.append({"pt": float(pt), "model": (tp - w * fp) / n,
                     "treat_all": prev - w * (1 - prev), "treat_none": 0.0})
    return rows
