"""A4: features learned from the raw RR sequence (D25).

Only the features change from A1. Instead of hand-built window statistics,
the input is the last 300 s of the participant's RR interval sampled at 1 Hz
(the most recent received beat at each second, standardised against the
session's own past, D09), and a MiniRocket-style transform (Dempster et al.
2021) turns it into ~1,500 features:

  * 84 fixed kernels of length 9, weights -1 except three weights of 2
    (all C(9,3) placements), as in MiniRocket;
  * dilations 1, 2, 4, 8, 16, 32 (receptive fields up to 257 s);
  * for each kernel x dilation, 3 biases taken as quantiles (0.25, 0.5, 0.75)
    of the convolution output of one randomly chosen TRAINING sequence;
  * pooling by PPV, the proportion of positions where output > bias.

Simplifications versus the reference implementation, stated for the report:
'valid' convolution (no padding) and three fixed bias quantiles instead of a
low-discrepancy sequence. Biases are fitted on training sessions only.

A regularised logistic regression is fitted on the transform (the reference
uses a ridge classifier; logistic gives the probabilities the forecast needs).
"""

from __future__ import annotations

from itertools import combinations

import numpy as np

KERNELS = np.array(list(combinations(range(9), 3)))          # 84 x 3 positions of weight 2
DILATIONS = (1, 2, 4, 8, 16, 32)
QUANTILES = (0.25, 0.5, 0.75)


def _conv(X: np.ndarray, d: int) -> np.ndarray:
    """All 84 kernel outputs for dilation d: shape (84, n, L - 8d).
    With weights -1/+2, output = -sum(all 9 taps) + 3 * sum(three chosen taps)."""
    L = X.shape[1] - 8 * d
    taps = np.stack([X[:, j * d: j * d + L] for j in range(9)])  # 9 x n x L
    total = taps.sum(0)
    return np.stack([3 * taps[k].sum(0) - total for k in KERNELS])


class MiniRocketLite:
    def __init__(self, seed: int = 0):
        self.seed = seed

    def fit(self, X: np.ndarray):
        rng = np.random.default_rng(self.seed)
        X = np.asarray(X, dtype=np.float32)
        self.biases_ = {}
        for d in DILATIONS:
            ex = X[rng.integers(len(X))][None, :]
            out = _conv(ex, d)[:, 0, :]                          # 84 x L
            self.biases_[d] = np.quantile(out, QUANTILES, axis=1).T  # 84 x 3
        return self

    def transform(self, X: np.ndarray, chunk: int = 2000) -> np.ndarray:
        X = np.asarray(X, dtype=np.float32)
        feats = []
        for i in range(0, len(X), chunk):
            part = []
            for d in DILATIONS:
                out = _conv(X[i:i + chunk], d)                   # 84 x n x L
                b = self.biases_[d]
                for q in range(len(QUANTILES)):
                    part.append((out > b[:, q][:, None, None]).mean(axis=2).T)  # n x 84
            feats.append(np.hstack(part))
        return np.vstack(feats)
