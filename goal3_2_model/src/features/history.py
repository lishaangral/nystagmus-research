"""Event-history features: what is known at t about earlier verified onsets.

These give the reference model A0-history (D10). Oscillations cluster in time
(66 of 92 onsets follow another within 60 s), so any physiological model must
beat a model that knows only the timing of earlier events.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

NO_EVENT_GAP_S = 3600.0   # stand-in "time since last event" before the first event


def history_columns(taus: list[int]) -> list[str]:
    return (["log_since_last_end", "any_prior", "n_onsets_60", "n_onsets_300"]
            + [f"hawkes_{tau}" for tau in taus])


HISTORY_COLUMNS = history_columns([10, 30, 100, 300])


def history_features(grid_t: np.ndarray, events: pd.DataFrame, taus: list[int]) -> pd.DataFrame:
    starts = np.sort(events.start.values)
    ends = np.sort(events.end.values)

    k_end = np.searchsorted(ends, grid_t, side="right")
    padded = np.concatenate([[np.nan], ends])          # padded[k] = k-th smallest end
    last_end = padded[k_end]
    since = np.where(np.isnan(last_end), NO_EVENT_GAP_S, grid_t - last_end)

    k_now = np.searchsorted(starts, grid_t, side="right")
    out = {
        "log_since_last_end": np.log1p(since),
        "any_prior": (k_now > 0).astype(float),
        "n_onsets_60": (k_now - np.searchsorted(starts, grid_t - 60, side="right")).astype(float),
        "n_onsets_300": (k_now - np.searchsorted(starts, grid_t - 300, side="right")).astype(float),
    }
    # discrete-time analogue of a multi-scale exponential Hawkes kernel
    for tau in taus:
        lag = grid_t[:, None] - starts[None, :]
        out[f"hawkes_{tau}"] = np.where(lag >= 0, np.exp(-np.clip(lag, 0, None) / tau), 0.0).sum(axis=1)
    return pd.DataFrame(out)
