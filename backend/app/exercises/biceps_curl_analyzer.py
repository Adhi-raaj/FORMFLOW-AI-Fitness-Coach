from collections import deque
from statistics import median


class BicepsCurlAnalyzer:
    """Confidence-aware, per-arm biceps-curl repetition state machine."""

    def __init__(
        self,
        extended_threshold=145.0,
        flexed_threshold=75.0,
        min_range_of_motion=55.0,
        min_confidence=0.65,
        smoothing_window=5,
        cooldown_seconds=0.35,
    ):
        if flexed_threshold >= extended_threshold:
            raise ValueError("Flexed threshold must be below extended threshold.")
        self.extended_threshold = float(extended_threshold)
        self.flexed_threshold = float(flexed_threshold)
        self.min_range_of_motion = float(min_range_of_motion)
        self.min_confidence = float(min_confidence)
        self.smoothing_window = int(smoothing_window)
        self.cooldown_seconds = float(cooldown_seconds)
        self.reset()

    def reset(self):
        self.repetitions = 0
        self.phase = "waiting"
        self._angles = deque(maxlen=self.smoothing_window)
        self._start_angle = None
        self._extended_angle = None
        self._minimum_angle = None
        self._last_rep_time = None
        self.last_rep_summary = None

    def update(self, angle, confidence=1.0, timestamp=None):
        if angle is None or confidence is None or confidence < self.min_confidence:
            return self._result(False, "Elbow landmark confidence is too low.")

        angle = float(angle)
        if not 0.0 <= angle <= 180.0:
            return self._result(False, "Invalid elbow angle.")

        self._angles.append(angle)
        smoothed = float(median(self._angles))

        if timestamp is None:
            timestamp = 0.0
        timestamp = float(timestamp)

        if self.phase == "waiting":
            if smoothed >= self.extended_threshold:
                self.phase = "extended"
                self._extended_angle = smoothed
            return self._result(True, "Start from a comfortably extended arm.", smoothed)

        if self.phase == "extended":
            if smoothed >= self.extended_threshold:
                self._extended_angle = smoothed
            elif smoothed <= self.flexed_threshold:
                self.phase = "curling"
                self._start_angle = self._extended_angle or smoothed
                self._minimum_angle = smoothed
            return self._result(True, "Curl your forearm upward with control.", smoothed)

        if self.phase == "curling":
            self._minimum_angle = min(self._minimum_angle, smoothed)
            if smoothed >= self.extended_threshold:
                rom = self._start_angle - self._minimum_angle
                cooldown_ok = (
                    self._last_rep_time is None
                    or timestamp - self._last_rep_time >= self.cooldown_seconds
                )
                if rom >= self.min_range_of_motion and cooldown_ok:
                    self.repetitions += 1
                    self._last_rep_time = timestamp
                    self.last_rep_summary = {
                        "repetition": self.repetitions,
                        "range_of_motion": round(rom, 1),
                        "lowest_elbow_angle": round(self._minimum_angle, 1),
                    }
                    message = "Good curl. Return smoothly and avoid swinging."
                else:
                    message = "Partial curl not counted. Use a comfortable, fuller range."
                self.phase = "extended"
                self._start_angle = None
                self._minimum_angle = None
                self._extended_angle = smoothed
                return self._result(True, message, smoothed, rep_completed=(rom >= self.min_range_of_motion and cooldown_ok))

        return self._result(True, "Control the movement; avoid swinging your upper arm.", smoothed)

    def _result(self, valid, message, angle=None, rep_completed=False):
        return {
            "valid": bool(valid),
            "phase": self.phase,
            "repetitions": self.repetitions,
            "elbow_angle": round(angle, 1) if angle is not None else None,
            "message": message,
            "rep_completed": rep_completed,
            "rep_summary": self.last_rep_summary if rep_completed else None,
        }
