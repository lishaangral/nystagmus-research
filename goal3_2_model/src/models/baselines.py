"""A0 reference models (D10).

A0-prevalence  predicts the training base rate at every second. Its Brier score
               is the reference for the Brier skill score.
A0-history     the A1 learner restricted to event-history features: a
               discrete-time, multi-scale approximation of a self-exciting
               (Hawkes 1971) process. It answers "how much can be forecast from
               clustering alone?"
"""

from __future__ import annotations

import numpy as np


class PrevalenceModel:
    def fit(self, X, y):
        self.p_ = float(np.mean(y))
        return self

    def predict_proba(self, X):
        return np.column_stack([np.full(len(X), 1 - self.p_), np.full(len(X), self.p_)])


def prevalence_factory():
    return PrevalenceModel()
