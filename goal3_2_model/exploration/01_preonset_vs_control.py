"""Exploration 01: pre-onset (-60..0 s) windows vs control windows (>= 90 s from any event).

Shows the Simpson's-paradox trap: pooled across sessions, heart rate before onset
looks much lower (Cohen's d about -1.23), but within each session the sign is
inconsistent. This is why every model compares each day with itself (D09).
Also counts clustered events (66 of 92 have another event in the preceding 60 s).
"""
import numpy as np
import pandas as pd
from load import sessions


def feats(rr, t0, t1):
    s = rr[(~rr.artefact) & (rr.RR_Time_s >= t0) & (rr.RR_Time_s < t1)]
    if len(s) < 8:
        return None
    x, t = s.RR_Interval_ms.values, s.RR_Time_s.values
    d = np.diff(x)
    return dict(meanRR=x.mean(), sdnn=x.std(ddof=1), rmssd=np.sqrt((d ** 2).mean()),
                hr=60000 / x.mean(), slopeRR=np.polyfit(t - t[0], x, 1)[0])


rows, ctrl, clustered = [], [], 0
for sid, meta, rr, ev in sessions():
    starts, ends = ev.Start_Session_Time_s.values, ev.End_Session_Time_s.values
    for i, r in ev.iterrows():
        ts = r.Start_Session_Time_s
        others = np.delete(np.r_[starts, ends], [i, i + len(starts)])
        isclust = bool(((others > ts - 60) & (others < ts)).any())
        clustered += isclust
        f = feats(rr, ts - 60, ts)
        if f:
            rows.append({**f, "session": sid, "clustered": isclust})
    guard = np.r_[starts, ends]
    for t in np.arange(rr.RR_Time_s.min() + 60, rr.RR_Time_s.max(), 30.0):
        if len(guard) and (np.abs(guard - t) < 90).any():
            continue
        f = feats(rr, t - 60, t)
        if f:
            ctrl.append({**f, "session": sid})
P, C = pd.DataFrame(rows), pd.DataFrame(ctrl)
print(f"events={len(P)} clustered (another event within previous 60 s)={clustered} control windows={len(C)}")
for k in ["hr", "meanRR", "rmssd", "sdnn", "slopeRR"]:
    a, b = P[k], C[k]
    d = (a.mean() - b.mean()) / np.sqrt((a.var() + b.var()) / 2)
    print(f"pooled {k:8s} pre={a.mean():8.2f} ctrl={b.mean():8.2f} d={d:+.2f}")
print("\nwithin-session z of pre-onset HR and RMSSD (controls of the same session as reference):")
for s, g in P.groupby("session"):
    c = C[C.session == s]
    print(f"{s} n={len(g):3d} z_HR={(g.hr.mean() - c.hr.mean()) / c.hr.std():+.2f} "
          f"z_RMSSD={(g.rmssd.mean() - c.rmssd.mean()) / c.rmssd.std():+.2f}")
