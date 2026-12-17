"""Leave-one-session-out splits (D15). Each recording day is held out once."""

from __future__ import annotations


def loso(session_ids: list[str]):
    for test in session_ids:
        yield [s for s in session_ids if s != test], test
