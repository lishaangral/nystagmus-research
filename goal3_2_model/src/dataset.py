"""Assemble the per-second decision table used by every approach.

Physiological features do not depend on the event labels, so they are built
once per session. Event-dependent parts (history features, at-risk mask, time
to next onset) are rebuilt from any event list, which is how event-time
surrogates are evaluated (D17).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .data import Session
from .features import causal_zscore, window_features
from .features.history import history_columns, history_features
from .labels import at_risk_mask, time_to_next_onset


def physio_columns(cfg: dict) -> list[str]:
    from .features import PHYSIO_BASES
    return [f"{b}_{W}" for W in cfg["features"]["windows_s"] for b in PHYSIO_BASES]


def session_grid(s: Session, cfg: dict) -> np.ndarray:
    step = cfg["grid_step_s"]
    return np.arange(np.ceil(s.t_first), np.floor(s.t_last) + step, step)


def build_physio(s: Session, cfg: dict) -> pd.DataFrame:
    fc = cfg["features"]
    t = session_grid(s, cfg)
    raw = window_features(s.beats, t, fc["windows_s"], fc["rise_edge_s"], fc["min_beats"])
    z = causal_zscore(raw, fc["zscore_min_periods"]).fillna(0.0)
    z.insert(0, "t", t)
    return z


def add_event_parts(phys: pd.DataFrame, s: Session, events: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    t = phys.t.values
    df = phys.copy()
    hist = history_features(t, events, cfg["features"]["hawkes_tau_s"])
    for c in hist.columns:
        df[c] = hist[c].values
    df["session"] = s.sid
    df["at_risk"] = at_risk_mask(t, events)
    df["tte"] = time_to_next_onset(t, events)
    df["__tte__"] = df["tte"]          # label-only column for A3, see models/a3_hazard.py
    df["t_end"] = s.t_last
    df["decision"] = df.at_risk & (t >= s.t_first + cfg["warmup_s"])
    df["log_day_rate"] = day_rate(t, events, df.at_risk.values, s.t_first + cfg["warmup_s"])
    return df


def day_rate(t: np.ndarray, events: pd.DataFrame, at_risk: np.ndarray, t0: float) -> np.ndarray:
    """Causal estimate of today's onset rate (per hour), D24.

    Posterior mean of a Poisson rate under the Jeffreys prior Gamma(1/2, 0):
    (onsets so far + 1/2) / (at-risk time so far). Uses only onsets that have
    begun by t and at-risk seconds up to t; no information from other days.
    """
    starts = np.sort(events.start.values)
    k = np.searchsorted(starts, t, side="right")
    exposure_h = np.maximum(np.cumsum(at_risk & (t >= t0)), 30) / 3600.0
    return np.log((k + 0.5) / exposure_h)


def build_table(sessions: list[Session], cfg: dict, physio_cache: dict | None = None,
                events_override: dict | None = None) -> pd.DataFrame:
    parts = []
    for s in sessions:
        phys = physio_cache[s.sid] if physio_cache else build_physio(s, cfg)
        ev = events_override[s.sid] if events_override else s.events
        parts.append(add_event_parts(phys, s, ev, cfg))
    table = pd.concat(parts, ignore_index=True)
    return table[table.decision].reset_index(drop=True)


def rr_level_columns(cfg: dict) -> list[str]:
    return [f"mean_rr_{W}" for W in cfg["features"]["windows_s"]]


DAY = ["log_day_rate"]

FEATURE_SETS = {
    "dayrate": lambda cfg: DAY,
    "dayrate+history": lambda cfg: DAY + history_columns(cfg["features"]["hawkes_tau_s"]),
    "rr_level+dayrate": lambda cfg: rr_level_columns(cfg) + DAY,
    "rr_level+dayrate+history": lambda cfg: rr_level_columns(cfg) + DAY + history_columns(cfg["features"]["hawkes_tau_s"]),
    "rr_level": rr_level_columns,
    "rr_level+history": lambda cfg: rr_level_columns(cfg) + history_columns(cfg["features"]["hawkes_tau_s"]),
    "history": lambda cfg: history_columns(cfg["features"]["hawkes_tau_s"]),
    "physio": physio_columns,
    "physio+history": lambda cfg: physio_columns(cfg) + history_columns(cfg["features"]["hawkes_tau_s"]),
}
