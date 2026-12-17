"""Hardware-independent logic for the Goal 3 recording pipeline."""

from __future__ import annotations

from dataclasses import dataclass
import struct
from typing import Iterable, Optional


class Goal1OscillationDetector:
    """
    Reproduce Goal 1's original nose-velocity trigger without its cooldown.

    The detector counts a reversal when the current and previous frame
    velocities have opposite signs and the current velocity passes the
    one-pixel threshold. After four reversals it returns True, resets only the
    reversal count, and can immediately begin accumulating the next trigger.
    """

    def __init__(
        self,
        required_reversals: int = 4,
        inactivity_timeout_s: float = 2.0,
        velocity_threshold_px: float = 1.0,
    ) -> None:
        if required_reversals < 1:
            raise ValueError("required_reversals must be positive")
        if inactivity_timeout_s <= 0 or velocity_threshold_px <= 0:
            raise ValueError("timeout and threshold must be positive")
        self.required_reversals = required_reversals
        self.inactivity_timeout_s = float(inactivity_timeout_s)
        self.velocity_threshold_px = float(velocity_threshold_px)
        self.previous_nose_x: Optional[float] = None
        self.previous_velocity = 0.0
        self.direction_changes = 0
        self.last_reversal_s: Optional[float] = None

    def reset_tracking(self) -> None:
        self.previous_nose_x = None
        self.previous_velocity = 0.0
        self.direction_changes = 0
        self.last_reversal_s = None

    def update(self, nose_x: float, timestamp_s: float) -> bool:
        """Process one EMA-filtered nose position and return True on a trigger."""
        nose_x = float(nose_x)
        timestamp_s = float(timestamp_s)

        if self.previous_nose_x is not None:
            velocity = nose_x - self.previous_nose_x
            if abs(velocity) >= self.velocity_threshold_px:
                if velocity * self.previous_velocity < 0:
                    self.direction_changes += 1
                    self.last_reversal_s = timestamp_s
            self.previous_velocity = velocity

        self.previous_nose_x = nose_x

        if (
            self.last_reversal_s is not None
            and timestamp_s - self.last_reversal_s > self.inactivity_timeout_s
        ):
            self.direction_changes = 0

        if self.direction_changes >= self.required_reversals:
            self.direction_changes = 0
            return True
        return False


@dataclass(frozen=True)
class ReconstructedRR:
    rr_ms: float
    end_time_s: float
    valid: bool
    timing_reset: bool


class RRTimeReconstructor:
    """Reconstruct session-relative beat times from ordered RR durations."""

    def __init__(self, reset_gap_s: float = 3.0) -> None:
        self.reset_gap_s = float(reset_gap_s)
        self._last_end_s: Optional[float] = None

    def reset(self) -> None:
        self._last_end_s = None

    def add_packet(
        self, rr_intervals_ms: Iterable[float], received_s: float
    ) -> list[ReconstructedRR]:
        values = [float(value) for value in rr_intervals_ms]
        if not values:
            return []

        durations_s = [max(0.0, value) / 1000.0 for value in values]
        timing_reset = self._last_end_s is None

        if self._last_end_s is None:
            endpoints = [0.0] * len(values)
            cursor = float(received_s)
            for index in range(len(values) - 1, -1, -1):
                endpoints[index] = cursor
                cursor -= durations_s[index]
        else:
            endpoints = []
            cursor = self._last_end_s
            for duration_s in durations_s:
                cursor += duration_s
                endpoints.append(cursor)

            delivery_residual_s = float(received_s) - endpoints[-1]
            if delivery_residual_s > self.reset_gap_s or delivery_residual_s < -1.0:
                timing_reset = True
                cursor = float(received_s)
                for index in range(len(values) - 1, -1, -1):
                    endpoints[index] = cursor
                    cursor -= durations_s[index]

        self._last_end_s = endpoints[-1]
        return [
            ReconstructedRR(
                rr_ms=value,
                end_time_s=endpoints[index],
                valid=300.0 <= value <= 2000.0,
                timing_reset=timing_reset,
            )
            for index, value in enumerate(values)
        ]


class ConstantRateTimeline:
    """Map irregular capture timestamps onto a constant-rate video timeline."""

    def __init__(self, fps: float) -> None:
        if fps <= 0:
            raise ValueError("fps must be positive")
        self.fps = float(fps)
        self.start_s: Optional[float] = None
        self.last_frame_index = -1

    def claim_indices(self, session_time_s: float) -> list[int]:
        """Return constant-rate frame indices that should be emitted now."""
        session_time_s = float(session_time_s)
        if self.start_s is None:
            self.start_s = session_time_s
        target_index = max(0, int(round((session_time_s - self.start_s) * self.fps)))
        if target_index <= self.last_frame_index:
            return []
        indices = list(range(self.last_frame_index + 1, target_index + 1))
        self.last_frame_index = target_index
        return indices

    def video_time_s(self, session_time_s: float) -> float:
        if self.start_s is None:
            return 0.0
        return max(0.0, float(session_time_s) - self.start_s)


def parse_hr_measurement(data: bytearray) -> tuple[int, list[float]]:
    """Parse a Bluetooth Heart Rate Measurement (0x2A37) payload."""
    if not data:
        raise ValueError("empty heart-rate measurement")

    flags = data[0]
    hr_format_16bit = bool(flags & 0x01)
    rr_present = bool(flags & 0x10)
    offset = 1

    if hr_format_16bit:
        if len(data) < offset + 2:
            raise ValueError("truncated 16-bit heart-rate value")
        heart_rate = struct.unpack_from("<H", data, offset)[0]
        offset += 2
    else:
        if len(data) < offset + 1:
            raise ValueError("missing heart-rate value")
        heart_rate = data[offset]
        offset += 1

    if flags & 0x08:
        offset += 2

    rr_intervals_ms: list[float] = []
    if rr_present:
        while offset + 1 < len(data):
            rr_raw = struct.unpack_from("<H", data, offset)[0]
            rr_intervals_ms.append((rr_raw / 1024.0) * 1000.0)
            offset += 2

    return heart_rate, rr_intervals_ms
