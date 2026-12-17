"""A1: elastic-net logistic regression as a discrete-time hazard model (D14).

Each 1 s decision is a Bernoulli trial "does an onset occur in the next H s?",
which is the discrete-time survival formulation (Singer & Willett 1993)
applied at every landmark second (van Houwelingen 2007). The elastic net
(Zou & Hastie 2005) suits the strongly correlated multi-scale RR features:
the L1 part selects history lengths, the L2 part keeps correlated windows
together. No class re-weighting or resampling (van den Goorbergh et al. 2022);
rarity is handled by the decision threshold.
"""

from __future__ import annotations

from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def make_factory(max_iter: int):
    def factory(C: float, l1_ratio: float):
        return make_pipeline(StandardScaler(),
                             LogisticRegression(solver="saga", C=C, l1_ratio=l1_ratio,
                                                max_iter=max_iter, tol=1e-4))
    return factory
