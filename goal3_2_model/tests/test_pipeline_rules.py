"""Guards for the rules every result depends on: causality, labels, metrics.

Run from goal3_2_model/:  python -m unittest discover -s tests -v
"""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.data.loader import _flag_artefacts                       # noqa: E402
from src.evaluation.event_metrics import event_metrics            # noqa: E402
from src.evaluation.sample_metrics import threshold_metrics       # noqa: E402
from src.features.history import history_features                 # noqa: E402
from src.features.hrv import window_features                      # noqa: E402
from src.labels import at_risk_mask, horizon_label, time_to_next_onset  # noqa: E402


def beats(n=200, rr=800.0, delay=0.3):
    t = np.cumsum(np.full(n, rr / 1000))
    return pd.DataFrame({"t_end": t, "rr_ms": rr, "received_s": t + delay,
                         "seg": 1, "keep": True})


class Causality(unittest.TestCase):
    def test_future_beats_do_not_change_features(self):
        b = beats()
        grid = np.array([60.0])
        before = window_features(b, grid, [30], 5, 3)
        b2 = b.copy()
        b2.loc[b2.t_end > 60, "rr_ms"] = 400.0          # rewrite the future
        after = window_features(b2, grid, [30], 5, 3)
        pd.testing.assert_frame_equal(before, after)

    def test_beat_not_received_is_not_used(self):
        b = beats(delay=5.0)                            # every beat arrives 5 s late
        f = window_features(b, np.array([60.0]), [10], 5, 3)
        self.assertAlmostEqual(f["mean_rr_10"].iloc[0], 800.0)
        b.loc[(b.t_end > 55) & (b.t_end <= 60), "rr_ms"] = 400.0   # ended, not yet received
        g = window_features(b, np.array([60.0]), [10], 5, 3)
        self.assertAlmostEqual(g["mean_rr_10"].iloc[0], 800.0)

    def test_rmssd_ignores_difference_across_timing_reset(self):
        b = beats(100)
        b.loc[50:, "rr_ms"] = 1000.0
        b.loc[50:, "seg"] = 2
        f = window_features(b, np.array([b.t_end.iloc[-1] + 1]), [300], 5, 3)
        self.assertTrue(np.isneginf(f["ln_rmssd_300"].iloc[0]))     # log(0): no valid jump

    def test_history_uses_only_past_onsets(self):
        ev = pd.DataFrame({"start": [100.0], "end": [103.0]})
        h = history_features(np.array([99.0, 101.0]), ev, [10])
        self.assertEqual(h["any_prior"].tolist(), [0.0, 1.0])
        self.assertEqual(h["hawkes_10"].iloc[0], 0.0)


class Labels(unittest.TestCase):
    ev = pd.DataFrame({"start": [100.5, 104.5], "end": [103.5, 106.5]})

    def test_at_risk_excludes_only_active_seconds(self):
        t = np.arange(98.0, 109.0)
        self.assertEqual(t[~at_risk_mask(t, self.ev)].tolist(), [101, 102, 103, 105, 106])

    def test_overlapping_onsets_are_kept_as_targets(self):
        t = np.array([104.0])
        self.assertAlmostEqual(time_to_next_onset(t, self.ev)[0], 0.5)

    def test_right_censoring(self):
        y, obs = horizon_label(np.array([np.inf, np.inf]), np.array([10.0, 95.0]), 100.0, 10)
        self.assertEqual(obs.tolist(), [True, False])


class Artefacts(unittest.TestCase):
    def test_isolated_ectopic_flagged_and_level_shift_accepted(self):
        rr = np.r_[np.full(20, 800.0), 500.0, np.full(5, 800.0), np.full(30, 1100.0)]
        f = _flag_artefacts(rr, np.ones(len(rr)), 0.2, 11)
        self.assertTrue(f[20])
        self.assertFalse(f[-1])                         # sustained shift no longer rejected


class Metrics(unittest.TestCase):
    def test_confusion_matrix(self):
        m = threshold_metrics(np.array([1, 1, 0, 0]), np.array([0.9, 0.1, 0.8, 0.2]), 0.5)
        self.assertEqual((m["TP"], m["FN"], m["FP"], m["TN"]), (1, 1, 1, 1))

    def test_event_level_warning_and_false_alarm(self):
        t = np.arange(0.0, 100.0)
        p = np.zeros(100); p[[40, 80]] = 1.0             # warn before onset at 45; false at 80
        pred = pd.DataFrame({"session": "s", "t": t, "p": p})
        m = event_metrics(pred, {"s": np.array([45.0])}, 0.5, H=10, lead=1)
        self.assertEqual((m["warned_onsets"], m["false_alarms"]), (1, 1))
        self.assertEqual(m["median_lead_s"], 5.0)


class A3NoLeak(unittest.TestCase):
    def test_time_to_onset_column_is_not_used_for_prediction(self):
        from src.models.a3_hazard import OneSecondHazard
        rng = np.random.default_rng(0)
        X = rng.normal(size=(400, 3))
        tte = np.where(rng.random(400) < 0.1, 0.5, 50.0)
        m = OneSecondHazard(H=10, C=1.0, l1_ratio=0.5, max_iter=2000).fit(np.c_[X, tte], None)
        a = m.predict_proba(np.c_[X, tte])[:, 1]
        b = m.predict_proba(np.c_[X, np.full(400, np.inf)])[:, 1]
        np.testing.assert_array_equal(a, b)

    def test_horizon_conversion(self):
        from src.models.a3_hazard import OneSecondHazard
        m = OneSecondHazard(H=30, C=1.0, l1_ratio=0.5, max_iter=2000)
        m.hazard = lambda X: np.array([0.01])
        self.assertAlmostEqual(m.predict_proba(np.zeros((1, 2)))[0, 1], 1 - 0.99 ** 30)


if __name__ == "__main__":
    unittest.main()
