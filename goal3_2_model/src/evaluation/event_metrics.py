"""Event-level warning metrics (D16, D17), following the seizure-prediction
characteristic (Winterhalder et al. 2003) and its chance comparison
(Snyder et al. 2008).

Terms, for forecast horizon H:
  alarm row     a decision second whose risk p >= threshold
  raised alarm  an alarm row at least H s after the previous raised alarm;
                it asserts "an onset will occur in [t + min_lead, t + H]"
  false alarm   a raised alarm with no onset in that interval
  warned onset  an onset with at least one alarm row in [o - H, o - min_lead]
  lead time     o minus the earliest alarm row in that interval
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def _session_events(t: np.ndarray, alarm: np.ndarray, onsets: np.ndarray, H: float, lead: float):
    raised_false = raised = 0
    last = -np.inf
    for ti in t[alarm]:
        if ti >= last + H:
            raised += 1
            last = ti
            if not np.any((onsets >= ti + lead) & (onsets <= ti + H)):
                raised_false += 1
    warned, scorable, leads = 0, 0, []
    for o in onsets:
        win = (t >= o - H) & (t <= o - lead)
        if not win.any():
            continue
        scorable += 1
        hit = win & alarm
        if hit.any():
            warned += 1
            leads.append(o - t[hit].min())
    return {"raised": raised, "false_alarms": raised_false, "scorable_onsets": scorable,
            "warned_onsets": warned, "leads": leads, "alarm_s": int(alarm.sum()), "risk_s": int(len(t))}


def event_metrics(pred: pd.DataFrame, onsets_by_session: dict, thr: float, H: float, lead: float,
                  per_session: bool = False):
    """pred: columns session, t, p (decision rows only, one row per second)."""
    rows = []
    for sid, g in pred.groupby("session", sort=False):
        r = _session_events(g.t.values, g.p.values >= thr, onsets_by_session[sid], H, lead)
        r["session"] = sid
        rows.append(r)
    agg = _aggregate(rows)
    return (agg, [dict(_aggregate([r]), session=r["session"]) for r in rows]) if per_session else agg


def _aggregate(rows: list[dict]) -> dict:
    hours = sum(r["risk_s"] for r in rows) / 3600
    sc = sum(r["scorable_onsets"] for r in rows)
    w = sum(r["warned_onsets"] for r in rows)
    fa = sum(r["false_alarms"] for r in rows)
    leads = [x for r in rows for x in r["leads"]]
    return {"scorable_onsets": sc, "warned_onsets": w, "missed_onsets": sc - w,
            "event_sensitivity": w / sc if sc else float("nan"),
            "raised_alarms": sum(r["raised"] for r in rows), "false_alarms": fa,
            "FA_per_h": fa / hours if hours else float("nan"),
            "time_in_warning": sum(r["alarm_s"] for r in rows) / max(1, sum(r["risk_s"] for r in rows)),
            "median_lead_s": float(np.median(leads)) if leads else float("nan"),
            "at_risk_h": hours}


def thresholds_for(p: np.ndarray, n: int) -> np.ndarray:
    return np.unique(np.quantile(p, np.linspace(0.0, 1.0, n)))


def budget_threshold(pred: pd.DataFrame, onsets: dict, H: float, lead: float, budget: float, n: int) -> float:
    """Lowest threshold (= highest sensitivity) whose false-alarm rate is within budget."""
    best = np.inf
    for thr in thresholds_for(pred.p.values, n)[::-1]:
        if event_metrics(pred, onsets, thr, H, lead)["FA_per_h"] <= budget:
            best = thr
        else:
            break
    return float(best)


def chance_sensitivity(pred: pd.DataFrame, onsets: dict, thr: float, H: float, lead: float,
                       n_surr: int, rng: np.random.Generator) -> np.ndarray:
    """Event sensitivity of the same alarm sequence circularly shifted within
    each session: same time in warning and alarm structure, no alignment."""
    groups = [(sid, g.t.values, g.p.values >= thr) for sid, g in pred.groupby("session", sort=False)]
    out = np.empty(n_surr)
    for k in range(n_surr):
        rows = []
        for sid, t, a in groups:
            shifted = np.roll(a, rng.integers(1, len(a))) if len(a) > 1 else a
            rows.append(_session_events(t, shifted, onsets[sid], H, lead))
        out[k] = _aggregate(rows)["event_sensitivity"]
    return out
