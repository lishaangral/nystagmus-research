"""A5: unsupervised autonomic states (D26).

Only the representation changes: before any label is used, the multi-scale
RR-level features are reduced by PCA (Jolliffe & Cadima 2016) and a Gaussian
hidden Markov model (Rabiner 1989) is fitted to the training sessions'
second-by-second sequences. The number of states K is chosen by BIC on the
training sessions (Schwarz 1978). The state probabilities then feed the same
logistic model as A1.

Causality: the HMM state at second t is the FILTERED posterior
P(state_t | observations up to t), from the forward recursion alone. The usual
smoothed posterior (forward-backward) uses future data and is not used.
"""

from __future__ import annotations

import numpy as np
from hmmlearn.hmm import GaussianHMM
from scipy.special import logsumexp
from sklearn.decomposition import PCA


class AutonomicStates:
    def __init__(self, n_components: int = 3, k_grid=(2, 3, 4), seed: int = 0):
        self.n_components, self.k_grid, self.seed = n_components, k_grid, seed

    def fit(self, seqs: list[np.ndarray]):
        X = np.vstack(seqs)
        self.pca_ = PCA(self.n_components, random_state=self.seed).fit(X)
        Z = [self.pca_.transform(s) for s in seqs]
        Zc, lengths = np.vstack(Z), [len(z) for z in Z]
        best = None
        for k in self.k_grid:
            m = GaussianHMM(k, covariance_type="full", n_iter=100, random_state=self.seed).fit(Zc, lengths)
            bic = m.bic(Zc, lengths)
            if best is None or bic < best[0]:
                best = (bic, k, m)
        self.bic_, self.k_, self.hmm_ = best
        # order states by mean of the first PC so state labels are comparable across folds
        self.order_ = np.argsort(self.hmm_.means_[:, 0])
        return self

    def filtered(self, seq: np.ndarray) -> np.ndarray:
        """Causal state probabilities, shape (T, K), columns ordered by self.order_."""
        m = self.hmm_
        ll = m._compute_log_likelihood(self.pca_.transform(seq))
        logA = np.log(m.transmat_ + 1e-300)
        a = np.log(m.startprob_ + 1e-300) + ll[0]
        out = np.empty_like(ll)
        out[0] = a - logsumexp(a)
        for t in range(1, len(ll)):
            a = logsumexp(out[t - 1][:, None] + logA, axis=0) + ll[t]
            out[t] = a - logsumexp(a)
        return np.exp(out)[:, self.order_]
