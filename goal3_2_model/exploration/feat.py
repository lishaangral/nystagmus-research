"""Exploration-phase causal features and labels (superseded by src/features and src/labels)."""
import numpy as np
import pandas as pd
from load import grid, sessions

WINS = (5, 10, 20, 30, 60, 120, 300)


def roll_slope(y, w):
    s, x = pd.Series(y), pd.Series(np.arange(len(y), dtype=float))
    mx, my = x.rolling(w, min_periods=w // 2).mean(), s.rolling(w, min_periods=w // 2).mean()
    cxy = (x * s).rolling(w, min_periods=w // 2).mean() - mx * my
    vx = (x * x).rolling(w, min_periods=w // 2).mean() - mx * mx
    return (cxy / vx).values


def features(g, ev):
    F = pd.DataFrame({"t": g.t})
    hr, sqs, sqn = pd.Series(g.hr.values), pd.Series(g.sqsum.values), pd.Series(g.sqn.values)
    for w in WINS:
        F[f"hr_mean_{w}"] = hr.rolling(w, min_periods=w // 2).mean()
        F[f"hr_sd_{w}"] = hr.rolling(w, min_periods=w // 2).std()
        F[f"hr_slope_{w}"] = roll_slope(hr.values, w)
        F[f"rmssd_{w}"] = np.sqrt(sqs.rolling(w, min_periods=w // 2).sum()
                                  / sqn.rolling(w, min_periods=w // 2).sum().replace(0, np.nan))
    for a, b in ((5, 60), (10, 120), (30, 300), (60, 300)):
        F[f"hr_contrast_{a}_{b}"] = F[f"hr_mean_{a}"] - F[f"hr_mean_{b}"]
        F[f"rmssd_ratio_{a}_{b}"] = np.log(F[f"rmssd_{max(a, 10)}"] / F[f"rmssd_{b}"])
    phys = [c for c in F.columns if c != "t"]
    for c in phys:                                  # causal within-session z-score
        F[c] = (F[c] - F[c].expanding(120).mean()) / F[c].expanding(120).std()
    F["minutes_in"] = (F.t - F.t.iloc[0]) / 60
    s = ev.Start_Session_Time_s.values if len(ev) else np.array([])
    e = ev.End_Session_Time_s.values if len(ev) else np.array([])
    tt = F.t.values
    last_end = np.full(len(tt), np.nan)
    n60, n300, ncum = np.zeros(len(tt)), np.zeros(len(tt)), np.zeros(len(tt))
    for i, t in enumerate(tt):
        past = e[e <= t]
        if len(past):
            last_end[i] = t - past.max()
        ps = s[s <= t]
        ncum[i], n60[i], n300[i] = len(ps), (ps > t - 60).sum(), (ps > t - 300).sum()
    F["log_since_last"] = np.log1p(np.where(np.isnan(last_end), 3600, last_end))
    F["any_prior"] = ~np.isnan(last_end)
    F["n_last60"], F["n_last300"], F["n_cum"] = n60, n300, ncum
    F["osc_now"] = g.osc.values
    return F, phys


def labels(F, ev, H, gap=0):
    if len(ev) == 0:
        return np.zeros(len(F), bool)
    s, e = ev.Start_Session_Time_s.values, ev.End_Session_Time_s.values
    keep = np.r_[True, s[1:] - e[:-1] > gap] if gap > 0 else np.ones(len(s), bool)
    t, y = F.t.values, np.zeros(len(F), bool)
    for o in s[keep]:
        y |= (t < o) & (t >= o - H)
    return y


def build(H=10, gap=0):
    rows = []
    for sid, meta, rr, ev in sessions():
        F, phys = features(grid(rr, ev), ev)
        F["y"], F["session"] = labels(F, ev, H, gap), sid
        rows.append(F)
    D = pd.concat(rows, ignore_index=True)
    return D[~D.osc_now].dropna(subset=phys).reset_index(drop=True), phys
