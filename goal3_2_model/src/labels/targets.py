"""Forecast targets on the decision grid (D04, D11, D13).

Every verified onset is a target, including onsets that follow or overlap an
earlier oscillation. The only seconds removed are those during an oscillation,
because a new onset cannot begin while the head is already oscillating
(recurrent-event at-risk set).
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def at_risk_mask(grid_t: np.ndarray, events: pd.DataFrame) -> np.ndarray:
    active = np.zeros(len(grid_t), dtype=bool)
    for s, e in zip(events.start.values, events.end.values):
        active |= (grid_t >= s) & (grid_t <= e)
    return ~active


def time_to_next_onset(grid_t: np.ndarray, events: pd.DataFrame) -> np.ndarray:
    starts = np.concatenate([np.sort(events.start.values), [np.inf]])
    k = np.searchsorted(starts, grid_t, side="right")          # first onset strictly after t
    return starts[k] - grid_t


def horizon_label(tte: np.ndarray, grid_t: np.ndarray, t_end: float, H: float):
    """y = 1 if an onset occurs in (t, t+H].

    Returns (y, observed). A row with no onset whose horizon runs past the end
    of the recording is right-censored: we do not know it was negative (D13).
    """
    y = tte <= H
    observed = y | (grid_t + H <= t_end)
    return y.astype(int), observed
