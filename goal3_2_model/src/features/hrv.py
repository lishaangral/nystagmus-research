"""Causal multi-scale RR features on the 1 Hz decision grid.

At decision time t, a window of length W contains the accepted beats whose
interval ended at or after t - W and whose Bluetooth packet had arrived by t
(D06). All statistics are computed exactly from prefix sums.

Feature bases (D07, D08):
  mean_rr   mean RR interval (ms); longer RR = lower heart rate
  sd_rr     standard deviation of RR (SDNN over the window)
  cv_rr     100 * sd_rr / mean_rr (the report's Finding 2 measure)
  ln_rmssd  log RMSSD of successive differences inside one timing segment
  slope_rr  least-squares slope of RR against beat time (ms/s)
  rise_rr   mean RR of the last `edge` s minus mean RR of the first `edge` s
            of the window (the report's Finding 3 "change from starting level")
"""

from __future__ import annotations

import numpy as np
import pandas as pd

PHYSIO_BASES = ["mean_rr", "sd_rr", "cv_rr", "ln_rmssd", "slope_rr", "rise_rr"]


def _prefix(a: np.ndarray) -> np.ndarray:
    return np.concatenate([[0.0], np.cumsum(a, dtype=float)])


def window_features(beats: pd.DataFrame, grid_t: np.ndarray, windows: list[int],
                    edge_s: float, min_beats: int) -> pd.DataFrame:
    kept = beats[beats.keep].reset_index()          # `index` = original row number
    tb = kept.t_end.values
    x = kept.rr_ms.values
    avail = np.maximum.accumulate(kept.received_s.values)

    # successive difference belongs to beat j if beat j-1 is its true predecessor
    d = np.diff(x, prepend=np.nan)
    contiguous = np.diff(kept["index"].values, prepend=-2) == 1
    same_seg = np.diff(kept.seg.values, prepend=-1) == 0
    dvalid = contiguous & same_seg & ~np.isnan(d)
    d2 = np.where(dvalid, d, 0.0) ** 2

    S1, S2 = _prefix(x), _prefix(x * x)
    St, Stt, Stx = _prefix(tb), _prefix(tb * tb), _prefix(tb * x)
    D2, Dn = _prefix(d2), _prefix(dvalid.astype(float))

    hi = np.searchsorted(avail, grid_t, side="right")    # beats available by t
    out = {}
    with np.errstate(invalid="ignore", divide="ignore"):
        for W in windows:
            lo = np.minimum(np.searchsorted(tb, grid_t - W, side="left"), hi)
            n = (hi - lo).astype(float)
            ok = n >= min_beats
            mean = (S1[hi] - S1[lo]) / n
            var = (S2[hi] - S2[lo] - n * mean ** 2) / (n - 1)
            sd = np.sqrt(np.clip(var, 0, None))
            # differences of beats lo+1 .. hi-1 lie wholly inside the window
            lo1 = np.minimum(lo + 1, hi)
            nd = Dn[hi] - Dn[lo1]
            rmssd = np.sqrt((D2[hi] - D2[lo1]) / nd)
            mt = (St[hi] - St[lo]) / n
            vt = (Stt[hi] - Stt[lo]) / n - mt ** 2
            ct = (Stx[hi] - Stx[lo]) / n - mt * mean
            slope = ct / vt

            # rise: last `edge` s of the window minus its first `edge` s
            lo_last = np.maximum(np.searchsorted(tb, grid_t - edge_s, side="left"), lo)
            hi_first = np.minimum(np.searchsorted(tb, grid_t - W + edge_s, side="left"), hi)
            n_last, n_first = hi - lo_last, hi_first - lo
            rise = ((S1[hi] - S1[lo_last]) / n_last) - ((S1[hi_first] - S1[lo]) / n_first)
            rise[(n_last < 1) | (n_first < 1)] = np.nan

            cols = {"mean_rr": mean, "sd_rr": sd, "cv_rr": 100 * sd / mean,
                    "ln_rmssd": np.where(nd >= 2, np.log(rmssd), np.nan),
                    "slope_rr": slope, "rise_rr": rise}
            for name, v in cols.items():
                out[f"{name}_{W}"] = np.where(ok, v, np.nan)
    return pd.DataFrame(out)


def causal_zscore(df: pd.DataFrame, min_periods: int) -> pd.DataFrame:
    """Standardise each column by the session's own past (D09).

    Uses only values up to and including t, so no future information enters a
    decision. Rows before `min_periods` observations are left NaN.
    """
    mean = df.expanding(min_periods=min_periods).mean()
    std = df.expanding(min_periods=min_periods).std()
    return (df - mean) / std.replace(0, np.nan)
