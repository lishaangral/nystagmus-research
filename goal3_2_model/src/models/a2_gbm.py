"""A2: gradient-boosted decision trees (D14b, D22).

Only the learner changes from A1: same features, same folds, same thresholds
rule. Boosted trees can represent thresholds and interactions (for example
"low heart rate *and* a recent oscillation") that a linear logit cannot.
Tree ensembles remain the strongest general learners on tabular data
(Grinsztajn et al. 2022), but on clinical prediction tasks they show no
average advantage over logistic regression (Christodoulou et al. 2019), so
A2 tests whether this data is an exception.

scikit-learn's HistGradientBoostingClassifier implements the histogram
algorithm of LightGBM (Ke et al. 2017) on gradient boosting (Friedman 2001).
Shallow trees, a large minimum leaf and L2 shrinkage limit variance with ~90
events. No class weights (D14a).
"""

from __future__ import annotations

from sklearn.ensemble import HistGradientBoostingClassifier


def make_factory(cfg: dict):
    a2 = cfg["a2"]

    def factory(max_depth: int, max_iter: int):
        return HistGradientBoostingClassifier(
            max_depth=max_depth, max_iter=max_iter, learning_rate=a2["learning_rate"],
            min_samples_leaf=a2["min_samples_leaf"], l2_regularization=a2["l2_regularization"],
            early_stopping=False, random_state=cfg["evaluation"]["seed"])
    return factory
