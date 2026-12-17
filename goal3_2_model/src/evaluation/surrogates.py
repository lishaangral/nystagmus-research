"""Event-time surrogates (D17; Andrzejak et al. 2003).

All verified events of a session are shifted together by one random offset,
wrapping around the recording. Counts, durations and inter-event intervals are
preserved exactly, so clustering survives; only the alignment between events
and physiology is destroyed. A model that scores as well on surrogates as on
the real labels has found no physiological signal.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ..data import Session


def shifted_events(s: Session, rng: np.random.Generator, margin_s: float = 60.0) -> pd.DataFrame:
    ev = s.events.copy()
    if ev.empty:
        return ev
    L = s.t_last - s.t_first
    off = rng.uniform(margin_s, L - margin_s)
    dur = ev.end - ev.start
    start = s.t_first + (ev.start - s.t_first + off) % L
    ev = ev.assign(start=start, end=start + dur)
    return ev.sort_values("start").reset_index(drop=True)
