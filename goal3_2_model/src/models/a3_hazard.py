"""A3: one-second hazard model that forecasts every horizon (D23).

Only the target changes from A1. A1 fits a separate classifier per horizon
("onset within H s?"). A3 fits the instantaneous hazard once, on the
one-second target "onset within the next 1 s?", which is the grouped-time
(discrete) proportional-hazards model (Prentice & Gloeckler 1978) with a
logistic link, accurate when the per-second probability is small (Singer &
Willett 1993). The probability of onset within any horizon H then follows from
the product of per-second survival, holding the covariates at their value at
the landmark time t (van Houwelingen 2007):

    P(onset in (t, t+H]) = 1 - (1 - h(t))^H

So one fitted model answers every horizon, and the horizon used by an
application can be changed without retraining.

Implementation note. The pipeline passes the horizon-H label to `fit`. The
hazard needs the one-second label instead, so the A3 script appends the
time-to-next-onset column `__tte__` as the LAST feature column. `fit` builds
the one-second label from it and drops it; `predict_proba` drops it unused.
The test-set value of `__tte__` therefore never reaches the model
(tests/test_pipeline_rules.py::A3NoLeak).
"""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

TTE_COLUMN = "__tte__"


class OneSecondHazard:
    def __init__(self, H: float, C: float, l1_ratio: float, max_iter: int):
        self.H, self.C, self.l1_ratio, self.max_iter = H, C, l1_ratio, max_iter

    def fit(self, X, y_horizon):
        X = np.asarray(X, dtype=float)
        y1 = (X[:, -1] <= 1.0).astype(int)
        self.model_ = make_pipeline(StandardScaler(), LogisticRegression(
            solver="saga", C=self.C, l1_ratio=self.l1_ratio, max_iter=self.max_iter, tol=1e-4))
        self.model_.fit(X[:, :-1], y1)
        return self

    def hazard(self, X):
        return self.model_.predict_proba(np.asarray(X, dtype=float)[:, :-1])[:, 1]

    def predict_proba(self, X):
        p = 1.0 - (1.0 - self.hazard(X)) ** self.H
        return np.column_stack([1 - p, p])


def make_factory(H: float, max_iter: int):
    def factory(C: float, l1_ratio: float):
        return OneSecondHazard(H, C, l1_ratio, max_iter)
    return factory
