"""Exploration 05: which physiological feature family carries the signal, and is
it just time-in-session drift?

Results: heart-rate LEVEL carries it (AUC about 0.74 at H = 30 s; 5-min mean HR
alone 0.754); slopes, contrasts and RMSSD ratios are at chance. Time in session
alone is 0.497, and the 5-min HR effect survives removing each session's
quadratic time trend (0.700). Lower heart rate means higher risk.
"""
import importlib
import warnings

import numpy as np
from feat import build
from sklearn.metrics import roc_auc_score

warnings.filterwarnings("ignore")
pred = importlib.import_module("04_prediction_feasibility")

D, phys = build(30)
fam = {k: [c for c in phys if c.startswith(p) and ("ratio" not in c or "ratio" in p)]
       for k, p in [("hr_level", "hr_mean"), ("hr_contrast", "hr_contrast"), ("hr_slope", "hr_slope"),
                    ("hr_sd", "hr_sd"), ("rmssd", "rmssd_"), ("rmssd_ratio", "rmssd_ratio")]}
fam["rmssd"] = [c for c in fam["rmssd"] if "ratio" not in c]
for k, c in fam.items():
    print(f"{k:12s} AUC={pred.loso(D, c)[0]:.3f}")
print(f"minutes_in   AUC={pred.loso(D, ['minutes_in'])[0]:.3f}")
print(f"hr_mean_300  AUC={pred.loso(D, ['hr_mean_300'])[0]:.3f}")
a = []
for s in D.session.unique():
    d = D[D.session == s]
    if d.y.sum():
        r = d.hr_mean_300 - np.polyval(np.polyfit(d.minutes_in, d.hr_mean_300, 2), d.minutes_in)
        a.append(roc_auc_score(d.y, -r))
print("hr_mean_300 after removing per-session quadratic time trend: mean AUC %.3f" % np.mean(a))
