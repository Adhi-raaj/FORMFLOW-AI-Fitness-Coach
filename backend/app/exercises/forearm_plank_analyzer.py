"""Track forearm-plank sessions, valid holds, and alignment stability."""
from collections import deque
import statistics
import time


class ForearmPlankAnalyzer:
    def __init__(self, min_confidence=0.65, max_hip_angle_error=20.0,
                 max_body_line_angle=25.0, max_hip_deviation_ratio=0.08,
                 max_frame_gap=0.5, stability_window=30,
                 session_end_delay=2.0):
        if not 0 < min_confidence <= 1:
            raise ValueError("min_confidence must be between 0 and 1.")
        if min(max_hip_angle_error, max_body_line_angle,
               max_hip_deviation_ratio, max_frame_gap, session_end_delay) <= 0:
            raise ValueError("Alignment and timing thresholds must be positive.")
        self.min_confidence = float(min_confidence)
        self.max_hip_angle_error = float(max_hip_angle_error)
        self.max_body_line_angle = float(max_body_line_angle)
        self.max_hip_deviation_ratio = float(max_hip_deviation_ratio)
        self.max_frame_gap = float(max_frame_gap)
        self.session_end_delay = float(session_end_delay)
        self.stability_errors = deque(maxlen=stability_window)
        self.reset()

    def update(self, measurements, confidence, timestamp=None):
        now = time.monotonic() if timestamp is None else float(timestamp)
        confidence = float(confidence or 0.0)
        if measurements is None:
            hip_angle = hip_error = line_angle = deviation = None
        else:
            hip_angle = measurements.get("hip_angle")
            hip_error = measurements.get("hip_angle_error")
            line_angle = measurements.get("body_line_angle")
            deviation = measurements.get("hip_deviation_ratio")
            if any(v is None for v in (hip_angle, hip_error, line_angle, deviation)):
                hip_angle = hip_error = line_angle = deviation = None

        valid = bool(
            confidence >= self.min_confidence and hip_angle is not None
            and hip_error <= self.max_hip_angle_error
            and line_angle <= self.max_body_line_angle
            and deviation <= self.max_hip_deviation_ratio
        )
        session_completed = False
        session_summary = None
        if valid:
            if not self.session_active:
                self._start_session()
            if self._last_timestamp is not None:
                elapsed = now - self._last_timestamp
                if 0 < elapsed <= self.max_frame_gap and self._was_valid:
                    self.total_hold_seconds += elapsed
                    self.current_hold_seconds += elapsed
            self.best_hold_seconds = max(self.best_hold_seconds, self.current_hold_seconds)
            normalized_error = (
                0.40 * min(1.0, hip_error / self.max_hip_angle_error)
                + 0.30 * min(1.0, line_angle / self.max_body_line_angle)
                + 0.30 * min(1.0, deviation / self.max_hip_deviation_ratio)
            )
            self.stability_errors.append(normalized_error)
            self.latest_measurements = {
                "hip_angle": round(float(hip_angle), 1),
                "hip_angle_error": round(float(hip_error), 1),
                "body_line_angle": round(float(line_angle), 1),
                "hip_deviation_ratio": round(float(deviation), 4),
            }
            self._invalid_since = None
            phase = "holding"
        else:
            self.current_hold_seconds = 0.0
            phase = "adjust_position" if confidence >= self.min_confidence else "waiting"
            if self.session_active:
                if self._invalid_since is None:
                    self._invalid_since = now
                elif now - self._invalid_since >= self.session_end_delay:
                    session_summary = self._build_summary()
                    self.session_active = False
                    session_completed = True
                    self.session_number += 1
                    self._clear_session_metrics()

        self._last_timestamp = now
        self._was_valid = valid
        stability_score, alignment_score, consistency_score = self._stability_components()
        return {
            "phase": phase, "valid": valid, "hold_active": valid,
            "session_active": self.session_active,
            "session_completed": session_completed,
            "session_summary": session_summary,
            "session_number": self.session_number,
            "hold_duration_seconds": round(self.total_hold_seconds, 2),
            "current_hold_seconds": round(self.current_hold_seconds, 2),
            "best_hold_seconds": round(self.best_hold_seconds, 2),
            "stability_score": stability_score,
            "alignment_score": alignment_score,
            "consistency_score": consistency_score,
            "hip_angle": round(float(hip_angle), 1) if hip_angle is not None else None,
            "hip_angle_error": round(float(hip_error), 1) if hip_error is not None else None,
            "body_line_angle": round(float(line_angle), 1) if line_angle is not None else None,
            "hip_deviation_ratio": round(float(deviation), 4) if deviation is not None else None,
            "confidence": round(confidence, 3),
        }

    def _start_session(self):
        self._clear_session_metrics()
        self.session_active = True

    def _stability_components(self):
        """Return interpretable alignment and consistency scores (0-100).

        Only valid plank frames are included. The alignment score uses a
        weighted normalized error, with the configured validity thresholds
        representing the lower end of the acceptable range rather than a
        zero-score boundary. The consistency score penalizes variation in
        normalized alignment error across the recent frame window.
        """
        if not self.stability_errors:
            return None, None, None

        errors = list(self.stability_errors)
        mean_error = sum(errors) / len(errors)
        alignment_score = max(0.0, min(100.0, 100.0 - 50.0 * mean_error))

        variation = statistics.pstdev(errors) if len(errors) > 1 else 0.0
        consistency_score = max(0.0, min(100.0, 100.0 - 150.0 * variation))

        # Alignment matters most; consistency adds a smaller, independent
        # contribution so a steady but imperfect hold is not over-penalized.
        overall = 0.80 * alignment_score + 0.20 * consistency_score
        return round(overall, 1), round(alignment_score, 1), round(consistency_score, 1)

    def _stability_score(self):
        return self._stability_components()[0]

    def _build_summary(self):
        stability_score, alignment_score, consistency_score = self._stability_components()
        return {
            "session_number": self.session_number + 1,
            "hold_duration_seconds": round(self.total_hold_seconds, 2),
            "best_hold_seconds": round(self.best_hold_seconds, 2),
            "stability_score": stability_score,
            "alignment_score": alignment_score,
            "consistency_score": consistency_score,
            **(self.latest_measurements or {}),
        }

    def _clear_session_metrics(self):
        self.total_hold_seconds = 0.0
        self.current_hold_seconds = 0.0
        self.best_hold_seconds = 0.0
        self._last_timestamp = None
        self._was_valid = False
        self._invalid_since = None
        self.latest_measurements = None
        self.stability_errors.clear()

    def reset(self):
        self.session_number = 0
        self.session_active = False
        self._clear_session_metrics()
