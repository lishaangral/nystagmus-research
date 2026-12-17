"""Exploration-phase loader (superseded by src/ for all reported results).

Cleans RR, builds a per-session 1 Hz grid of heart rate, squared successive
differences and oscillation state. Kept so the exploratory numbers quoted in
study/ and HANDOVER.md can be reproduced. Its artefact filter is CENTRED (uses
future beats), which is fine for exploration but not for forecasting; the
causal version is src/data/loader.py.
"""
import glob
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = str(Path(__file__).resolve().parents[2] / "goal3_1_recording" / "private_data" / "sessions")


def load_session(d):
    sid = os.path.basename(d.rstrip("/"))
    meta = json.load(open(os.path.join(d, "session_metadata.json")))
    rr = pd.read_csv(os.path.join(d, "rr_intervals.csv"))
    ev = pd.read_csv(os.path.join(d, "actual oscillations.csv"))
    rr = rr.sort_values("RR_Time_s").reset_index(drop=True)
    rr["seg"] = rr["Timing_Reset"].cumsum()          # never difference across a reset
    med = rr.groupby("seg")["RR_Interval_ms"].transform(
        lambda s: s.rolling(11, center=True, min_periods=3).median())
    rr["artefact"] = (rr["Valid"] == 0) | ((rr["RR_Interval_ms"] - med).abs() > 0.2 * med)
    return sid, meta, rr, ev


def sessions():
    return [load_session(d) for d in sorted(glob.glob(ROOT + "/*/"))]


def grid(rr, ev, step=1.0):
    good = rr[~rr.artefact].copy()
    good["d"] = good.groupby("seg")["RR_Interval_ms"].diff()
    t0, t1 = np.floor(good.RR_Time_s.min()), np.ceil(good.RR_Time_s.max())
    T = np.arange(t0, t1 + step, step)
    hr = np.interp(T, good.RR_Time_s, 60000.0 / good.RR_Interval_ms)
    b = np.floor(good.RR_Time_s).astype(int)
    sq = pd.Series((good.d ** 2).values, index=b).groupby(level=0).agg(["sum", "count"]).reindex(T.astype(int))
    g = pd.DataFrame({"t": T, "hr": hr, "sqsum": sq["sum"].fillna(0).values, "sqn": sq["count"].fillna(0).values})
    near = np.searchsorted(good.RR_Time_s.values, T)
    prev = good.RR_Time_s.values[np.clip(near - 1, 0, len(good) - 1)]
    g["covered"] = (T - prev) < 2.5
    g["osc"] = False
    for _, e in ev.iterrows():
        s, en = e.Start_Session_Time_s, max(e.End_Session_Time_s, e.Start_Session_Time_s + 1)
        g.loc[(g.t >= np.floor(s)) & (g.t < np.ceil(en)), "osc"] = True
    return g
