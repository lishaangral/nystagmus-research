"""Load one Goal 3 session and clean its RR intervals.

Clock rules (goal3_1_recording/README.md): verified events and RR intervals are paired on
the session clock, `Start/End_Session_Time_s` against `RR_Time_s`.
`Packet_Received_s` is the time a beat became available to the laptop and is
used only to enforce causality (D06).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass
class Session:
    sid: str
    meta: dict
    beats: pd.DataFrame   # every RR row, with `keep` marking beats used for features
    events: pd.DataFrame  # verified oscillations: id, start, end (session clock, s)

    @property
    def t_first(self) -> float:
        return float(self.beats.loc[self.beats.keep, "t_end"].min())

    @property
    def t_last(self) -> float:
        return float(self.beats.loc[self.beats.keep, "t_end"].max())


def _flag_artefacts(rr: np.ndarray, seg: np.ndarray, rel: float, n_med: int) -> np.ndarray:
    """Causal artefact flag (D03): compare each beat with the median of the
    previous `n_med` in-range beats of the same timing segment.

    The reference median includes beats that were themselves flagged. An
    isolated ectopic beat cannot move a median, but a genuine, sustained
    change in heart rate is accepted once it fills half the window, so the
    filter cannot lock onto an outdated level.
    """
    flagged = np.zeros(len(rr), dtype=bool)
    history: list[float] = []
    current_seg = None
    for i, (value, s) in enumerate(zip(rr, seg)):
        if s != current_seg:
            history, current_seg = [], s
        if len(history) >= 3:
            med = float(np.median(history[-n_med:]))
            flagged[i] = abs(value - med) > rel * med
        history.append(value)
    return flagged


def load_session(path: Path, cfg: dict) -> Session:
    path = Path(path)
    meta = json.loads((path / "session_metadata.json").read_text())
    raw = pd.read_csv(path / "rr_intervals.csv")
    raw = raw.sort_values("RR_Time_s", kind="stable").reset_index(drop=True)

    beats = pd.DataFrame({
        "t_end": raw["RR_Time_s"].astype(float),
        "rr_ms": raw["RR_Interval_ms"].astype(float),
        "received_s": raw["Packet_Received_s"].astype(float),
        "seg": raw["Timing_Reset"].astype(int).cumsum(),
    })
    rcfg = cfg["rr"]
    in_range = (raw["Valid"] == 1) & beats.rr_ms.between(rcfg["valid_min_ms"], rcfg["valid_max_ms"])
    artefact = np.zeros(len(beats), dtype=bool)
    idx = np.where(in_range)[0]
    artefact[idx] = _flag_artefacts(beats.rr_ms.values[idx], beats.seg.values[idx],
                                    rcfg["artefact_rel_threshold"], rcfg["artefact_median_beats"])
    beats["in_range"] = in_range.values
    beats["artefact"] = artefact
    beats["keep"] = beats.in_range & ~beats.artefact

    ev = pd.read_csv(path / "actual oscillations.csv")
    events = pd.DataFrame({
        "id": ev["Oscillation_ID"].astype(str),
        "start": ev["Start_Session_Time_s"].astype(float),
        "end": ev["End_Session_Time_s"].astype(float),
    }).sort_values("start", kind="stable").reset_index(drop=True)

    return Session(sid=path.name, meta=meta, beats=beats, events=events)


def load_all(cfg: dict) -> list[Session]:
    root = Path(cfg["paths"]["sessions"])
    return [load_session(p, cfg) for p in sorted(root.glob("SESS_*")) if p.is_dir()]
