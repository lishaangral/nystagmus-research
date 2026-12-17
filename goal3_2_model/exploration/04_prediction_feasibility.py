"""Exploration 04: can onset be forecast at all? Leave-one-session-out, several
horizons, history vs physiology, with a circular-shift label null.

This answered "is a model possible?" before the main pipeline was built:
physiology-only logistic regression reached within-session AUC about 0.63-0.67,
above the null 95th percentile (about 0.60), at horizons 5-60 s.
"""
import warnings

import numpy as np
from feat import build
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
HIST = ["log_since_last", "any_prior", "n_last60", "n_last300", "n_cum", "minutes_in"]


def loso(D, cols, kind="lr", y=None):
    y = D.y.values if y is None else y
    p = np.full(len(D), np.nan)
    for s in D.session.unique():
        te = (D.session == s).values
        if y[te].sum() == 0:
            continue
        m = (make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=2000, class_weight="balanced"))
             if kind == "lr" else HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200,
                                                                 l2_regularization=1.0, class_weight="balanced"))
        m.fit(D.loc[~te, cols], y[~te])
        p[te] = m.predict_proba(D.loc[te, cols])[:, 1]
    ok = ~np.isnan(p)
    aucs = [roc_auc_score(y[(D.session == s).values & ok], p[(D.session == s).values & ok])
            for s in D.session.unique() if y[(D.session == s).values].sum() > 0]
    return np.mean(aucs), average_precision_score(y[ok], p[ok]), y[ok].mean(), aucs


def shifted(D, rng):
    y = D.y.values.copy()
    for s in D.session.unique():
        i = np.where((D.session == s).values)[0]
        y[i] = np.roll(y[i], rng.integers(len(i) // 10, len(i) - len(i) // 10))
    return y


if __name__ == "__main__":
    rng = np.random.default_rng(1)
    for H in (5, 10, 30, 60):
        D, phys = build(H)
        print(f"\nH={H}s prevalence={D.y.mean():.3f}")
        for name, cols in (("history", HIST), ("physio", phys), ("history+physio", HIST + phys)):
            for kind in ("lr", "hgb"):
                auc, ap, prev, _ = loso(D, cols, kind)
                print(f"  {name:15s} {kind:3s} within-session AUC={auc:.3f} PR-AUC lift={ap / prev:.1f}")
        null = [loso(D, phys, "lr", shifted(D, rng))[0] for _ in range(60)]
        print(f"  physio null AUC mean={np.mean(null):.3f} 95th={np.percentile(null, 95):.3f}")
