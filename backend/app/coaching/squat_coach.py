from time import monotonic


class SquatCoach:
    """
    Explainable, measurement-based squat cues.

    These thresholds are conservative engineering heuristics, not medical
    standards. Cues are withheld when measurements are unreliable.
    """

    def __init__(self, cooldown_seconds=3.0, knee_asymmetry_threshold=18.0):
        self.cooldown_seconds = float(cooldown_seconds)
        self.knee_asymmetry_threshold = float(knee_asymmetry_threshold)
        self._last_cue_id = None
        self._last_cue_time = 0.0

    def reset(self):
        self._last_cue_id = None
        self._last_cue_time = 0.0

    def _cue(self, cue_id, title, message, severity, confidence):
        now = monotonic()
        repeated_too_soon = (
            cue_id == self._last_cue_id
            and now - self._last_cue_time < self.cooldown_seconds
        )

        if not repeated_too_soon:
            self._last_cue_id = cue_id
            self._last_cue_time = now

        return {
            "cue_id": cue_id,
            "title": title,
            "message": message,
            "severity": severity,
            "confidence": round(max(0.0, min(float(confidence), 1.0)), 2),
            "is_new": not repeated_too_soon,
        }

    def evaluate(
        self,
        *,
        valid,
        phase,
        knee_angle,
        knee_confidence,
        left_knee_confidence,
        right_knee_confidence,
        knee_angle_asymmetry,
        calibrated,
        bottom_threshold,
    ):
        """Return one prioritized cue for the current squat frame."""

        if not valid or knee_angle is None or knee_confidence < 0.70:
            return {
                "cue_id": "measurement_unreliable",
                "title": "Improve camera view",
                "message": "Keep your hips, knees and ankles clearly visible to the camera.",
                "severity": "info",
                "confidence": 0.0,
                "is_new": False,
            }

        # Depth is only compared with the user's own calibration.
        if (
            calibrated
            and phase == "bottom"
            and bottom_threshold is not None
            and knee_angle > bottom_threshold
        ):
            return self._cue(
                "personal_depth",
                "Your calibrated range",
                "You have not quite reached your calibrated range yet. Only move deeper if it remains comfortable.",
                "guidance",
                knee_confidence,
            )

        # A front-view difference in 2D knee angles is only a screening cue:
        # camera angle and occlusion can also cause this difference.
        both_sides_reliable = (
            left_knee_confidence >= 0.75
            and right_knee_confidence >= 0.75
        )
        if (
            both_sides_reliable
            and knee_angle_asymmetry is not None
            and knee_angle_asymmetry >= self.knee_asymmetry_threshold
            and phase in {"descending", "bottom", "ascending"}
        ):
            return self._cue(
                "knee_angle_difference",
                "Check your symmetry",
                "Your left and right knee angles differ. Check that the camera is straight-on and move smoothly and evenly.",
                "guidance",
                min(left_knee_confidence, right_knee_confidence),
            )

        return {
            "cue_id": "good_movement",
            "title": "Keep it controlled",
            "message": "Good work. Continue with a smooth, comfortable movement.",
            "severity": "positive",
            "confidence": round(knee_confidence, 2),
            "is_new": False,
        }
