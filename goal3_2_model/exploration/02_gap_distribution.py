"""Exploration 02: is there a natural 'bout' cutoff in the gaps between oscillations?

Fits Gaussian mixtures with 1-3 components to log10(gap). BIC prefers ONE
component (171.8 vs 179.3 for two), median gap 23.5 s, so no bout cutoff is
imposed: every onset is a target (D13).
"""
import numpy as np
from load import sessions
from sklearn.mixture import GaussianMixture

gaps = []
for sid, meta, rr, ev in sessions():
    if len(ev) > 1:
        gaps += list(ev.Start_Session_Time_s.values[1:] - ev.End_Session_Time_s.values[:-1])
gaps = np.array(gaps)
print("n gaps", len(gaps), "quantiles 10/25/50/75/90:", np.percentile(gaps, [10, 25, 50, 75, 90]).round(1))
lg = np.log10(np.clip(gaps, 0.5, None)).reshape(-1, 1)
for k in (1, 2, 3):
    m = GaussianMixture(k, random_state=0, n_init=10).fit(lg)
    print(f"k={k} BIC={m.bic(lg):.1f} means(s)={np.round(10 ** m.means_.ravel(), 1)}")
