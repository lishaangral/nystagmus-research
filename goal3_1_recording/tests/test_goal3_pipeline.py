from __future__ import annotations

import unittest
import os
import tempfile

import cv2
import numpy as np

from goal3_1_recording.core import (
    ConstantRateTimeline,
    Goal1OscillationDetector,
    RRTimeReconstructor,
)
from goal3_1_recording.OscillationTracker import ACTUAL_HEADERS, SynchronizedVideoWriter


class ActualOscillationSchemaTests(unittest.TestCase):
    def test_schema_records_both_verified_event_boundaries(self):
        self.assertEqual(
            ACTUAL_HEADERS,
            [
                "Oscillation_ID",
                "Start_Video_Time_s",
                "Start_Readable_Video_Time",
                "End_Video_Time_s",
                "End_Readable_Video_Time",
                "Start_Session_Time_s",
                "End_Session_Time_s",
                "Duration_s",
                "Start_Timestamp_UTC",
                "End_Timestamp_UTC",
                "Source",
                "Notes",
            ],
        )


class Goal1DetectorTests(unittest.TestCase):
    def test_four_goal1_reversals_trigger(self):
        detector = Goal1OscillationDetector()
        positions = (100, 102, 100, 102, 100, 102)
        triggers = [
            detector.update(position, index * 0.2)
            for index, position in enumerate(positions)
        ]
        self.assertEqual(triggers.count(True), 1)
        self.assertEqual(detector.direction_changes, 0)

    def test_no_cooldown_allows_immediate_second_trigger(self):
        detector = Goal1OscillationDetector()
        positions = (100, 102, 100, 102, 100, 102, 100, 102, 100, 102)
        triggers = [
            detector.update(position, index * 0.15)
            for index, position in enumerate(positions)
        ]
        self.assertEqual(triggers.count(True), 2)

    def test_inactivity_resets_partial_count(self):
        detector = Goal1OscillationDetector()
        for timestamp, position in ((0.0, 100), (0.2, 102), (0.4, 100), (0.6, 102)):
            detector.update(position, timestamp)
        self.assertEqual(detector.direction_changes, 2)
        detector.update(102, 3.0)
        self.assertEqual(detector.direction_changes, 0)

    def test_zero_velocity_behavior_matches_goal1(self):
        detector = Goal1OscillationDetector()
        positions = (100, 102, 102, 100)
        triggers = [
            detector.update(position, index * 0.2)
            for index, position in enumerate(positions)
        ]
        self.assertFalse(any(triggers))
        self.assertEqual(detector.direction_changes, 0)


class RRReconstructionTests(unittest.TestCase):
    def test_rr_rows_continue_and_mark_reanchor(self):
        reconstructor = RRTimeReconstructor(reset_gap_s=3.0)
        first = reconstructor.add_packet([800.0, 900.0], 10.0)
        self.assertAlmostEqual(first[0].end_time_s, 9.1)
        self.assertAlmostEqual(first[1].end_time_s, 10.0)
        self.assertTrue(first[0].timing_reset)

        second = reconstructor.add_packet([1000.0], 11.2)
        self.assertAlmostEqual(second[0].end_time_s, 11.0)
        self.assertFalse(second[0].timing_reset)

        after_gap = reconstructor.add_packet([800.0], 20.0)
        self.assertAlmostEqual(after_gap[0].end_time_s, 20.0)
        self.assertTrue(after_gap[0].timing_reset)


class VideoTimelineTests(unittest.TestCase):
    def test_irregular_capture_maps_to_constant_rate_indices(self):
        timeline = ConstantRateTimeline(fps=10.0)
        self.assertEqual(timeline.claim_indices(5.0), [0])
        self.assertEqual(timeline.claim_indices(5.04), [])
        self.assertEqual(timeline.claim_indices(5.21), [1, 2])
        self.assertAlmostEqual(timeline.video_time_s(6.0), 1.0)

    def test_real_mp4_uses_constant_rate_timeline(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = os.path.join(temporary, "timeline.mp4")
            writer = SynchronizedVideoWriter(path, fps=10.0, width=64, height=48)
            writer.add_frame(np.zeros((96, 128, 3), dtype=np.uint8), 5.0)
            writer.add_frame(np.full((96, 128, 3), 100, dtype=np.uint8), 5.04)
            writer.add_frame(np.full((96, 128, 3), 200, dtype=np.uint8), 5.21)
            writer.close()

            video = cv2.VideoCapture(path)
            self.assertTrue(video.isOpened())
            self.assertAlmostEqual(video.get(cv2.CAP_PROP_FPS), 10.0, places=1)
            self.assertEqual(int(video.get(cv2.CAP_PROP_FRAME_COUNT)), 3)
            self.assertEqual(int(video.get(cv2.CAP_PROP_FRAME_WIDTH)), 64)
            self.assertEqual(int(video.get(cv2.CAP_PROP_FRAME_HEIGHT)), 48)
            video.release()


if __name__ == "__main__":
    unittest.main()
