
from statistics import median


class SquatCalibrator:
    """
    Learns a user's comfortable squat depth from completed reps.

    Each sample represents one completed, comfortable squat:
    - standing_angle: average knee angle while standing
    - bottom_angle: lowest reliable knee angle during the rep
    - confidence: confidence of the measurements (0 to 1)

    The resulting threshold is personalized but conservative.
    """

    def __init__(
        self,
        required_reps=3,
        min_confidence=0.70,
        depth_margin=8.0,
        min_range_of_motion=25.0
    ):
        if required_reps < 3:
            raise ValueError("At least 3 calibration reps are required.")

        self.required_reps = required_reps
        self.min_confidence = min_confidence
        self.depth_margin = depth_margin
        self.min_range_of_motion = min_range_of_motion

        self.samples = []
        self.calibration = None

    def add_rep(self, standing_angle, bottom_angle, confidence):
        """Add measurements from one completed comfortable squat."""

        if self.calibration is not None:
            return {
                "accepted": False,
                "message": "Calibration is already complete."
            }

        if standing_angle is None or bottom_angle is None:
            return {
                "accepted": False,
                "message": "Missing knee-angle measurements."
            }

        standing_angle = float(standing_angle)
        bottom_angle = float(bottom_angle)
        confidence = float(confidence)

        if not (
            0 <= standing_angle <= 180
            and 0 <= bottom_angle <= 180
            and 0 <= confidence <= 1
        ):
            return {
                "accepted": False,
                "message": "Measurements are outside valid ranges."
            }

        if confidence < self.min_confidence:
            return {
                "accepted": False,
                "message": "Measurement confidence is too low."
            }

        if bottom_angle >= standing_angle:
            return {
                "accepted": False,
                "message": "Bottom angle must be below standing angle."
            }

        range_of_motion = standing_angle - bottom_angle

        if range_of_motion < self.min_range_of_motion:
            return {
                "accepted": False,
                "message": "Movement range is too small."
            }

        self.samples.append({
            "standing_angle": standing_angle,
            "bottom_angle": bottom_angle,
            "confidence": confidence
        })

        return {
            "accepted": True,
            "completed_reps": len(self.samples),
            "required_reps": self.required_reps,
            "ready": len(self.samples) >= self.required_reps,
            "message": "Calibration repetition recorded."
        }

    def finalize(self):
        """Calculate personalized squat thresholds."""

        if len(self.samples) < self.required_reps:
            raise ValueError(
                f"Need {self.required_reps} valid calibration reps."
            )

        standing_angles = [
            sample["standing_angle"] for sample in self.samples
        ]

        bottom_angles = [
            sample["bottom_angle"] for sample in self.samples
        ]

        median_standing = median(standing_angles)
        median_bottom = median(bottom_angles)

        observed_range = median_standing - median_bottom

        if observed_range < self.min_range_of_motion:
            raise ValueError(
                "Calibration movement range is insufficient."
            )

        # Set the threshold slightly above the user's typical
        # comfortable bottom angle, without making it too shallow.
        personalized_threshold = min(
            median_bottom + self.depth_margin,
            median_standing - self.min_range_of_motion
        )

        self.calibration = {
            "standing_angle": round(median_standing, 2),
            "comfortable_bottom_angle": round(median_bottom, 2),
            "bottom_threshold": round(personalized_threshold, 2),
            "observed_range_of_motion": round(observed_range, 2),
            "samples_used": len(self.samples),
            "average_confidence": round(
                sum(s["confidence"] for s in self.samples)
                / len(self.samples),
                3
            )
        }

        return self.calibration

    def reset(self):
        """Clear calibration data and start again."""
        self.samples.clear()
        self.calibration = None

    @property
    def progress(self):
        return {
            "completed_reps": len(self.samples),
            "required_reps": self.required_reps,
            "ready": len(self.samples) >= self.required_reps
        }
