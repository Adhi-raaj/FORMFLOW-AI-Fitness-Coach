
from collections import deque
import time


class MovementAnalyzer:
    """
    Tracks joint-angle movement across consecutive frames.

    Provides:
    - Exponential moving average smoothing
    - Angular velocity estimation
    - Movement direction classification
    """

    def __init__(
        self,
        smoothing_factor=0.3,
        history_size=10,
        velocity_threshold=8.0
    ):
        if not 0 < smoothing_factor <= 1:
            raise ValueError("Smoothing factor must be in (0, 1].")

        self.smoothing_factor = smoothing_factor
        self.history_size = history_size
        self.velocity_threshold = velocity_threshold

        self.smoothed_angles = {}
        self.history = {}

    def update(self, joint_name, angle, timestamp=None):
        """
        Update one joint measurement.

        Timestamp must be in seconds and should increase
        monotonically between consecutive measurements.
        """

        if angle is None:
            return {
                "angle": None,
                "smoothed_angle": None,
                "angular_velocity": None,
                "movement": "unknown"
            }

        angle = float(angle)

        if not 0 <= angle <= 180:
            raise ValueError("Joint angle must be between 0 and 180.")

        if timestamp is None:
            timestamp = time.monotonic()

        timestamp = float(timestamp)

        previous_smoothed = self.smoothed_angles.get(joint_name)

        if previous_smoothed is None:
            smoothed = angle
        else:
            alpha = self.smoothing_factor

            smoothed = (
                alpha * angle
                + (1 - alpha) * previous_smoothed
            )

        self.smoothed_angles[joint_name] = smoothed

        if joint_name not in self.history:
            self.history[joint_name] = deque(
                maxlen=self.history_size
            )

        history = self.history[joint_name]

        velocity = None

        if history:
            previous_angle, previous_time = history[-1]
            elapsed = timestamp - previous_time

            if elapsed <= 0:
                raise ValueError(
                    "Timestamps must increase between measurements."
                )

            velocity = (
                smoothed - previous_angle
            ) / elapsed

        history.append((smoothed, timestamp))

        if velocity is None:
            movement = "unknown"
        elif velocity > self.velocity_threshold:
            movement = "extending"
        elif velocity < -self.velocity_threshold:
            movement = "flexing"
        else:
            movement = "stable"

        return {
            "angle": round(angle, 2),
            "smoothed_angle": round(smoothed, 2),
            "angular_velocity": (
                round(velocity, 2)
                if velocity is not None
                else None
            ),
            "movement": movement
        }

    def reset(self, joint_name=None):
        """Reset one joint or all tracked joints."""

        if joint_name is None:
            self.smoothed_angles.clear()
            self.history.clear()
        else:
            self.smoothed_angles.pop(joint_name, None)
            self.history.pop(joint_name, None)
