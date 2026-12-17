"""
Goal 3 full-session recorder.

Records one complete video, stores every Polar H9 RR interval, and writes a
timestamp whenever Goal 1's original detector triggers. There is no baseline
calibration and no cooldown. Candidate timestamps are navigation hints for
later manual review of the full video.
"""

from __future__ import annotations

import asyncio
import csv
import datetime as dt
import json
import math
import os
import threading
import time
from typing import Any

import cv2
import mediapipe as mp
from bleak import BleakClient, BleakScanner

try:
    from .core import (
        ConstantRateTimeline,
        Goal1OscillationDetector,
        RRTimeReconstructor,
        parse_hr_measurement,
    )
except ImportError:  # Allows: python goal3/OscillationTracker.py
    from core import (
        ConstantRateTimeline,
        Goal1OscillationDetector,
        RRTimeReconstructor,
        parse_hr_measurement,
    )


GOAL3_DIR = os.path.dirname(os.path.abspath(__file__))
PRIVATE_DATA_DIR = os.path.join(GOAL3_DIR, "private_data")
HR_MEASUREMENT_UUID = "00002a37-0000-1000-8000-00805f9b34fb"
DEVICE_NAME_PREFIX = "Polar H9"
BLE_SCAN_TIMEOUT_S = 15

REQUIRED_DIRECTION_CHANGES = 4
OSCILLATION_TIMEOUT_S = 2.0
VELOCITY_THRESHOLD_PX = 1.0
EMA_ALPHA = 0.4
VIDEO_OUTPUT_FPS = 30.0
VIDEO_OUTPUT_WIDTH = 640
VIDEO_OUTPUT_HEIGHT = 360
WINDOW_NAME = "Head Movement Tracker"

RR_HEADERS = [
    "RR_Index",
    "RR_Time_s",
    "RR_Timestamp_UTC",
    "RR_Interval_ms",
    "Heart_Rate",
    "Packet_Received_s",
    "Valid",
    "Timing_Reset",
]

CANDIDATE_HEADERS = [
    "Candidate_ID",
    "Session_Time_s",
    "Video_Time_s",
    "Readable_Video_Time",
    "Video_Frame",
    "Timestamp_UTC",
]

ACTUAL_HEADERS = [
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
]


def utc_iso(value: dt.datetime) -> str:
    return value.astimezone(dt.timezone.utc).isoformat(timespec="milliseconds")


def readable_duration(seconds: float) -> str:
    total_milliseconds = max(0, int(round(seconds * 1000)))
    milliseconds = total_milliseconds % 1000
    total_seconds = total_milliseconds // 1000
    seconds_part = total_seconds % 60
    total_minutes = total_seconds // 60
    minutes_part = total_minutes % 60
    hours = total_minutes // 60
    return f"{hours:02d}:{minutes_part:02d}:{seconds_part:02d}.{milliseconds:03d}"


class SessionStorage:
    """Own the append-only Goal 3 CSV files for one session."""

    def __init__(self, session_id: str, metadata: dict[str, Any]) -> None:
        self.session_id = session_id
        self.session_dir = os.path.join(PRIVATE_DATA_DIR, "sessions", session_id)
        os.makedirs(self.session_dir, exist_ok=True)
        self.video_path = os.path.join(self.session_dir, "full_session.mp4")
        self.rr_path = os.path.join(self.session_dir, "rr_intervals.csv")
        self.candidates_path = os.path.join(
            self.session_dir, "probable oscillations.csv"
        )
        self.actual_path = os.path.join(
            self.session_dir, "actual oscillations.csv"
        )
        self.video_link_path = os.path.join(self.session_dir, "video_link.txt")
        self.metadata_path = os.path.join(self.session_dir, "session_metadata.json")
        self._lock = threading.Lock()
        self._rr_index = 0
        self._candidate_index = 0

        self._rr_file = open(
            self.rr_path, "w", newline="", encoding="utf-8", buffering=1
        )
        self._rr_writer = csv.DictWriter(self._rr_file, fieldnames=RR_HEADERS)
        self._rr_writer.writeheader()

        self._candidate_file = open(
            self.candidates_path,
            "w",
            newline="",
            encoding="utf-8",
            buffering=1,
        )
        self._candidate_writer = csv.DictWriter(
            self._candidate_file, fieldnames=CANDIDATE_HEADERS
        )
        self._candidate_writer.writeheader()

        # Human-reviewed labels are filled after recording. Create the template
        # now so every Goal 3 session has the same research-data structure.
        with open(self.actual_path, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=ACTUAL_HEADERS)
            writer.writeheader()

        # Keep the remotely backed-up recording discoverable even when the
        # local MP4 is removed to save space.
        with open(self.video_link_path, "w", encoding="utf-8") as file:
            file.write(f"Session ID: {session_id}\n")
            file.write("Google Drive video URL: \n")
        self.write_metadata(metadata)

    def write_metadata(self, metadata: dict[str, Any]) -> None:
        temporary_path = self.metadata_path + ".tmp"
        with open(temporary_path, "w", encoding="utf-8") as handle:
            json.dump(metadata, handle, indent=2)
        os.replace(temporary_path, self.metadata_path)

    def append_rr_packet(
        self,
        rows,
        heart_rate: int,
        packet_received_s: float,
        session_start_utc: dt.datetime,
    ) -> None:
        with self._lock:
            for item in rows:
                self._rr_index += 1
                timestamp = session_start_utc + dt.timedelta(seconds=item.end_time_s)
                self._rr_writer.writerow(
                    {
                        "RR_Index": self._rr_index,
                        "RR_Time_s": f"{item.end_time_s:.6f}",
                        "RR_Timestamp_UTC": utc_iso(timestamp),
                        "RR_Interval_ms": f"{item.rr_ms:.6f}",
                        "Heart_Rate": heart_rate,
                        "Packet_Received_s": f"{packet_received_s:.6f}",
                        "Valid": int(item.valid),
                        "Timing_Reset": int(item.timing_reset),
                    }
                )
            self._rr_file.flush()

    def append_candidate(
        self,
        session_time_s: float,
        video_time_s: float,
        session_start_utc: dt.datetime,
    ) -> str:
        with self._lock:
            self._candidate_index += 1
            candidate_id = f"{self.session_id}_CAND_{self._candidate_index:04d}"
            timestamp = session_start_utc + dt.timedelta(seconds=session_time_s)
            self._candidate_writer.writerow(
                {
                    "Candidate_ID": candidate_id,
                    "Session_Time_s": f"{session_time_s:.6f}",
                    "Video_Time_s": f"{video_time_s:.6f}",
                    "Readable_Video_Time": readable_duration(video_time_s),
                    "Video_Frame": int(round(video_time_s * VIDEO_OUTPUT_FPS)),
                    "Timestamp_UTC": utc_iso(timestamp),
                }
            )
            self._candidate_file.flush()
            return candidate_id

    @property
    def rr_count(self) -> int:
        return self._rr_index

    @property
    def candidate_count(self) -> int:
        return self._candidate_index

    def close(self) -> None:
        with self._lock:
            self._rr_file.close()
            self._candidate_file.close()


class HeartRateState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.connected = False
        self.current_bpm = 0
        self.last_packet_s = -math.inf


class SynchronizedVideoWriter:
    """Write an MP4 whose playback time follows the monotonic session clock."""

    def __init__(self, path: str, fps: float, width: int, height: int) -> None:
        self.path = path
        self.fps = float(fps)
        self.width = int(width)
        self.height = int(height)
        self.timeline = ConstantRateTimeline(self.fps)
        self.writer = cv2.VideoWriter(
            path,
            cv2.VideoWriter_fourcc(*"mp4v"),
            self.fps,
            (self.width, self.height),
        )
        if not self.writer.isOpened():
            raise RuntimeError(f"Could not create full-session video: {path}")
        self._last_source_frame = None
        self.frames_written = 0

    @property
    def start_s(self) -> float | None:
        return self.timeline.start_s

    def add_frame(self, frame, session_time_s: float) -> None:
        if frame.shape[1] != self.width or frame.shape[0] != self.height:
            shrinking = self.width < frame.shape[1] or self.height < frame.shape[0]
            frame = cv2.resize(
                frame,
                (self.width, self.height),
                interpolation=cv2.INTER_AREA if shrinking else cv2.INTER_LINEAR,
            )

        indices = self.timeline.claim_indices(session_time_s)
        if not indices:
            self._last_source_frame = frame.copy()
            return

        for index_position, _frame_index in enumerate(indices):
            is_final_index = index_position == len(indices) - 1
            if is_final_index or self._last_source_frame is None:
                self.writer.write(frame)
            else:
                self.writer.write(self._last_source_frame)
            self.frames_written += 1
        self._last_source_frame = frame.copy()

    def video_time_s(self, session_time_s: float) -> float:
        return self.timeline.video_time_s(session_time_s)

    def close(self) -> None:
        self.writer.release()


async def interruptible_wait(stop_event: threading.Event, seconds: float) -> None:
    for _ in range(max(1, int(seconds * 10))):
        if stop_event.is_set():
            return
        await asyncio.sleep(0.1)


async def ble_main_loop(
    stop_event: threading.Event,
    session_clock,
    session_start_utc: dt.datetime,
    storage: SessionStorage,
    hr_state: HeartRateState,
) -> None:
    reconstructor = RRTimeReconstructor()

    while not stop_event.is_set():
        try:
            print("[BLE] Scanning for Polar H9...")
            devices = await BleakScanner.discover(timeout=BLE_SCAN_TIMEOUT_S)
            if stop_event.is_set():
                return
            polar = next(
                (
                    device
                    for device in devices
                    if device.name and DEVICE_NAME_PREFIX.lower() in device.name.lower()
                ),
                None,
            )
            if polar is None:
                print("[BLE] Polar H9 not found. Retrying in 5 seconds...")
                await interruptible_wait(stop_event, 5.0)
                continue

            disconnected = asyncio.Event()

            def on_disconnect(_client) -> None:
                with hr_state.lock:
                    hr_state.connected = False
                reconstructor.reset()
                disconnected.set()
                print("[BLE] Polar H9 disconnected.")

            def on_notification(_sender, data: bytearray) -> None:
                packet_received_s = session_clock()
                try:
                    heart_rate, rr_values = parse_hr_measurement(data)
                except (ValueError, IndexError) as error:
                    print(f"[BLE] Ignored malformed packet: {error}")
                    return

                reconstructed = reconstructor.add_packet(
                    rr_values, packet_received_s
                )
                storage.append_rr_packet(
                    reconstructed,
                    heart_rate,
                    packet_received_s,
                    session_start_utc,
                )
                with hr_state.lock:
                    hr_state.current_bpm = heart_rate
                    hr_state.last_packet_s = packet_received_s

            print(f"[BLE] Connecting to {polar.name}...")
            async with BleakClient(
                polar.address,
                timeout=20.0,
                disconnected_callback=on_disconnect,
            ) as client:
                if not client.is_connected:
                    continue
                with hr_state.lock:
                    hr_state.connected = True
                reconstructor.reset()
                await client.start_notify(HR_MEASUREMENT_UUID, on_notification)
                print("[BLE] Connected. Every RR interval is being stored.")

                while not stop_event.is_set() and not disconnected.is_set():
                    await asyncio.sleep(0.25)

                if client.is_connected:
                    try:
                        await client.stop_notify(HR_MEASUREMENT_UUID)
                    except Exception:
                        pass

        except Exception as error:
            with hr_state.lock:
                hr_state.connected = False
            reconstructor.reset()
            print(f"[BLE] Error: {error}. Retrying in 5 seconds...")
            await interruptible_wait(stop_event, 5.0)


def ble_thread_entry(*args) -> None:
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(ble_main_loop(*args))
    finally:
        loop.close()


def main() -> None:
    session_id = dt.datetime.now().strftime("SESS_%Y%m%d_%H%M%S")
    session_start_utc = dt.datetime.now(dt.timezone.utc)
    session_start_clock = time.perf_counter()

    def session_clock() -> float:
        return time.perf_counter() - session_start_clock

    metadata: dict[str, Any] = {
        "session_id": session_id,
        "goal": 3,
        "session_start_utc": utc_iso(session_start_utc),
        "session_end_utc": None,
        "session_duration_s": None,
        "baseline_calibration": False,
        "cooldown_s": 0,
        "required_direction_changes": REQUIRED_DIRECTION_CHANGES,
        "oscillation_timeout_s": OSCILLATION_TIMEOUT_S,
        "velocity_threshold_px": VELOCITY_THRESHOLD_PX,
        "ema_alpha": EMA_ALPHA,
        "video_file": "full_session.mp4",
        "probable_oscillations_file": "probable oscillations.csv",
        "actual_oscillations_file": "actual oscillations.csv",
        "video_link_file": "video_link.txt",
        "manual_review_status": "not_reviewed",
        "manual_review_result": None,
        "verified_oscillation_count": None,
        "video_output_fps": VIDEO_OUTPUT_FPS,
        "video_output_resolution": [VIDEO_OUTPUT_WIDTH, VIDEO_OUTPUT_HEIGHT],
        "video_start_s": None,
        "rr_timestamp_method": (
            "Reconstructed locally from RR durations; the first interval after "
            "connection or a timing gap is anchored to BLE packet reception time."
        ),
    }
    storage = SessionStorage(session_id, metadata)
    hr_state = HeartRateState()
    stop_event = threading.Event()
    ble_thread = threading.Thread(
        target=ble_thread_entry,
        args=(
            stop_event,
            session_clock,
            session_start_utc,
            storage,
            hr_state,
        ),
        daemon=True,
    )
    ble_thread.start()

    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    if not cap.isOpened():
        stop_event.set()
        ble_thread.join(timeout=BLE_SCAN_TIMEOUT_S + 5)
        storage.close()
        raise RuntimeError("Could not open camera 0")

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 1280
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 720
    camera_reported_fps = cap.get(cv2.CAP_PROP_FPS)
    if camera_reported_fps <= 0 or camera_reported_fps > 120:
        camera_reported_fps = 30.0

    metadata["camera_resolution"] = [width, height]
    metadata["camera_reported_fps"] = float(camera_reported_fps)
    storage.write_metadata(metadata)

    video_writer = SynchronizedVideoWriter(
        storage.video_path,
        VIDEO_OUTPUT_FPS,
        VIDEO_OUTPUT_WIDTH,
        VIDEO_OUTPUT_HEIGHT,
    )
    face_mesh = mp.solutions.face_mesh.FaceMesh()
    detector = Goal1OscillationDetector(
        required_reversals=REQUIRED_DIRECTION_CHANGES,
        inactivity_timeout_s=OSCILLATION_TIMEOUT_S,
        velocity_threshold_px=VELOCITY_THRESHOLD_PX,
    )
    smoothed_nose_x = None
    nose_y = None
    last_detection_flash_s = -math.inf
    metadata_has_video_start = False

    print("=" * 72)
    print("  GOAL 3: FULL VIDEO + EVERY RR + OSCILLATION TIMESTAMPS")
    print(f"  Session: {session_id}")
    print(f"  Data: {storage.session_dir}")
    print("  Baseline calibration: OFF")
    print("  Trigger cooldown: OFF")
    print("  Detection begins immediately. Press ESC to stop safely.")
    print("=" * 72)

    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW_NAME, 640, 360)

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("[CAMERA] Frame read failed; ending the session.")
                break

            now_s = session_clock()
            clean_frame = frame.copy()
            video_writer.add_frame(clean_frame, now_s)
            if not metadata_has_video_start and video_writer.start_s is not None:
                metadata["video_start_s"] = round(video_writer.start_s, 6)
                storage.write_metadata(metadata)
                metadata_has_video_start = True

            h, w = frame.shape[:2]
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = face_mesh.process(rgb_frame)

            if results.multi_face_landmarks:
                face_landmarks = results.multi_face_landmarks[0]
                nose = face_landmarks.landmark[1]
                raw_nose_x = int(nose.x * w)
                nose_y = int(nose.y * h)

                if smoothed_nose_x is None:
                    smoothed_nose_x = raw_nose_x
                else:
                    smoothed_nose_x = int(
                        EMA_ALPHA * raw_nose_x
                        + (1.0 - EMA_ALPHA) * smoothed_nose_x
                    )

                cv2.circle(frame, (smoothed_nose_x, nose_y), 5, (0, 255, 0), -1)
                cv2.putText(
                    frame,
                    f"Nose: ({smoothed_nose_x}, {nose_y})",
                    (smoothed_nose_x + 10, nose_y - 8),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (0, 255, 0),
                    2,
                )

                if detector.update(smoothed_nose_x, now_s):
                    last_detection_flash_s = now_s
                    video_time_s = video_writer.video_time_s(now_s)
                    candidate_id = storage.append_candidate(
                        now_s, video_time_s, session_start_utc
                    )
                    print(
                        f"[CANDIDATE] {candidate_id} | "
                        f"video {readable_duration(video_time_s)}"
                    )

            with hr_state.lock:
                connected = hr_state.connected
                bpm = hr_state.current_bpm
                last_packet_s = hr_state.last_packet_s

            cv2.putText(
                frame,
                f"Session: {session_id}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (220, 220, 220),
                2,
            )
            cv2.putText(
                frame,
                f"REC {readable_duration(video_writer.video_time_s(now_s))}",
                (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.75,
                (0, 0, 255),
                2,
            )

            if smoothed_nose_x is not None and nose_y is not None:
                cv2.putText(
                    frame,
                    f"Nose: X={smoothed_nose_x}  Y={nose_y}",
                    (10, h - 120),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 255),
                    2,
                )

            status_color = (
                (0, 255, 0)
                if detector.direction_changes == 0
                else (0, 255, 255)
            )
            if detector.direction_changes >= 2:
                status_color = (0, 165, 255)
            cv2.putText(
                frame,
                f"Dir Changes: {detector.direction_changes}/{REQUIRED_DIRECTION_CHANGES}",
                (10, h - 90),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                status_color,
                2,
            )
            cv2.putText(
                frame,
                f"Candidates: {storage.candidate_count}",
                (10, h - 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (200, 200, 200),
                2,
            )

            if connected and now_s - last_packet_s < 5:
                hr_text = f"HR: {bpm} bpm | RR rows: {storage.rr_count}"
                hr_color = (0, 255, 0)
            elif connected:
                hr_text = "HR: stale data"
                hr_color = (0, 255, 255)
            else:
                hr_text = "HR: disconnected - video still recording"
                hr_color = (0, 0, 255)
            cv2.putText(
                frame,
                hr_text,
                (10, h - 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                hr_color,
                2,
            )

            if now_s - last_detection_flash_s < 1.0:
                cv2.putText(
                    frame,
                    "OSCILLATION CANDIDATE!",
                    (50, 120),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1.1,
                    (0, 0, 255),
                    3,
                )

            cv2.imshow(WINDOW_NAME, frame)
            if cv2.waitKey(1) & 0xFF == 27:
                break

    finally:
        print("[SYSTEM] Stopping safely and finalizing the full video...")
        stop_event.set()
        cap.release()
        face_mesh.close()
        cv2.destroyAllWindows()
        video_writer.close()
        ble_thread.join(timeout=BLE_SCAN_TIMEOUT_S + 5)

        metadata["session_end_utc"] = utc_iso(dt.datetime.now(dt.timezone.utc))
        metadata["session_duration_s"] = round(session_clock(), 3)
        metadata["video_start_s"] = (
            round(video_writer.start_s, 6)
            if video_writer.start_s is not None
            else None
        )
        metadata["video_frames_written"] = video_writer.frames_written
        metadata["video_duration_s"] = round(
            video_writer.frames_written / VIDEO_OUTPUT_FPS, 3
        )
        metadata["rr_rows"] = storage.rr_count
        metadata["candidate_count"] = storage.candidate_count
        storage.write_metadata(metadata)
        storage.close()
        print(f"[SYSTEM] Session saved at {storage.session_dir}")


if __name__ == "__main__":
    main()
