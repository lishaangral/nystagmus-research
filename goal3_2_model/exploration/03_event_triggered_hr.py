"""Exploration 03: average heart rate around onsets (-180 s to +90 s) against a
circular-shift null with a family-wise 95% band.

Result: no lag crosses the family-wise band for any minimum quiet gap
(0, 30, 60, 90 s), with or without slow-drift removal. There is no sharp
pre-onset heartbeat transient; this is why the task is framed as a slow-state
forecast (D01).
"""
import numpy as np
import pandas as pd
from load import grid, sessions

rng = np.random.default_rng(0)
LAGS = np.arange(-180, 91)
S = sessions()


def prep(detrend):
    out = {}
    for sid, meta, rr, ev in S:
        g = grid(rr, ev)
        x = g.hr.values.copy()
        if detrend:
            x = x - pd.Series(x).rolling(301, center=True, min_periods=60).median().values
        out[sid] = (g.t.values, (x - np.nanmean(x)) / np.nanstd(x), ev)
    return out


def onsets(ev, gap):
    if len(ev) == 0:
        return np.array([])
    s, e = ev.Start_Session_Time_s.values, ev.End_Session_Time_s.values
    keep = np.r_[True, s[1:] - e[:-1] > gap] if gap > 0 else np.ones(len(s), bool)
    return s[keep]


def eta(data, gap, shift=False):
    segs = []
    for sid, (t, x, ev) in data.items():
        on = onsets(ev, gap)
        if len(on) == 0:
            continue
        if shift:
            L = t[-1] - t[0]
            on = t[0] + ((on - t[0] + rng.uniform(0, L)) % L)
        for i in np.round(on - t[0]).astype(int):
            j = i + LAGS
            ok = (j >= 0) & (j < len(x))
            v = np.full(len(LAGS), np.nan)
            v[ok] = x[j[ok]]
            segs.append(v)
    return np.nanmean(np.array(segs), 0), len(segs)


for detrend in (False, True):
    data = prep(detrend)
    for gap in (0, 30, 60, 90):
        m, n = eta(data, gap)
        null = np.array([eta(data, gap, True)[0] for _ in range(1000)])
        fw = np.nanpercentile(np.nanmax(np.abs(null - np.nanmean(null, 0)), 1), 95)
        sig = np.abs(m - np.nanmean(null, 0)) > fw
        print(f"detrend={detrend} gap>{gap:3d}s onsets={n:3d} family-wise band=+-{fw:.2f}z lags beyond band={sig.sum()}")
