from app.analysis.movement_analyzer import MovementAnalyzer


class SquatAnalyzer:
    """
    Confidence-aware squat repetition counter.

    A repetition is counted only after:
    1. Descending movement is confirmed.
    2. Squat depth is maintained for enough frames.
    3. Ascending movement is confirmed.
    4. Standing position is reached again.
    """

    def __init__(
        self,
        standing_threshold=160,
        bottom_threshold=110,
        transition_frames=2,
        bottom_confirm_frames=2,
        cooldown_seconds=0.8,
        min_confidence=0.5,
        hysteresis=5,
        smoothing_factor=0.3
    ):
        if bottom_threshold >= standing_threshold:
            raise ValueError(
                "Bottom threshold must be below standing threshold."
            )

        self.standing_threshold = standing_threshold
        self.bottom_threshold = bottom_threshold
        self.transition_frames = transition_frames
        self.bottom_confirm_frames = bottom_confirm_frames
        self.cooldown_seconds = cooldown_seconds
        self.min_confidence = min_confidence
        self.hysteresis = hysteresis

        self.movement_analyzer = MovementAnalyzer(
            smoothing_factor=smoothing_factor
        )

        self.phase = "standing"
        self.repetitions = 0
        self.last_rep_time = None

        self.descent_frames = 0
        self.bottom_frames = 0
        self.ascent_frames = 0
        self.standing_frames = 0

        # Metrics collected during the current repetition.
        self.rep_start_angle = None
        self.rep_min_angle = None
        self.rep_asymmetry_total = 0.0
        self.rep_asymmetry_samples = 0
        self.rep_max_asymmetry = None
        self.rep_min_confidence = 1.0
        self.last_rep_summary = None

        # Preserve the most recent reliable upright angle before descent.
        self.standing_reference_angle = None

    def set_bottom_threshold(self, threshold):
        """Update the personalized squat-depth threshold."""

        threshold = float(threshold)

        if not 0 < threshold < self.standing_threshold:
            raise ValueError(
                "Bottom threshold must be positive "
                "and below the standing threshold."
            )

        self.bottom_threshold = threshold
        self.reset()

    def update(self, measurements, timestamp=None):
        """
        Expected measurements:
            left_knee: angle in degrees
            right_knee: angle in degrees

        Optional:
            left_knee_confidence: 0 to 1
            right_knee_confidence: 0 to 1

        If confidence values are omitted, angle measurements
        are treated as valid. Live integration must supply them.
        """

        valid_angles = []
        valid_confidences = []

        for side in ("left", "right"):
            angle = measurements.get(f"{side}_knee")
            confidence = measurements.get(
                f"{side}_knee_confidence", 1.0
            )

            if angle is None or confidence is None:
                continue

            if not self.min_confidence <= confidence <= 1.0:
                continue

            if not 0 <= angle <= 180:
                continue

            valid_angles.append(float(angle))
            valid_confidences.append(float(confidence))

        if not valid_angles:
            return self._result(
                valid=False,
                message="Knee measurements unreliable."
            )

        # Average whichever reliable knee measurements are available.
        knee_angle = sum(valid_angles) / len(valid_angles)

        movement = self.movement_analyzer.update(
            "knee",
            knee_angle,
            timestamp
        )

        angle = movement["smoothed_angle"]
        movement_direction = movement["movement"]
        frame_confidence = min(valid_confidences)
        knee_asymmetry = measurements.get("knee_angle_asymmetry")

        if timestamp is None:
            import time
            timestamp = time.monotonic()

        timestamp = float(timestamp)

        rep_completed = False
        rep_summary = None

        # While still upright, keep a reference angle. Do this before the
        # phase transition so the first frames of descent cannot replace it.
        if (
            self.phase == "standing"
            and angle >= self.standing_threshold - self.hysteresis
        ):
            self.standing_reference_angle = angle

        # Collect metrics while a repetition is underway.
        if self.phase in {"descending", "bottom", "ascending"}:
            self.rep_min_angle = (
                angle if self.rep_min_angle is None
                else min(self.rep_min_angle, angle)
            )
            self.rep_min_confidence = min(
                self.rep_min_confidence, frame_confidence
            )
            if knee_asymmetry is not None:
                asymmetry = float(knee_asymmetry)
                self.rep_asymmetry_total += asymmetry
                self.rep_asymmetry_samples += 1
                self.rep_max_asymmetry = (
                    asymmetry if self.rep_max_asymmetry is None
                    else max(self.rep_max_asymmetry, asymmetry)
                )

        # 1. STANDING -> DESCENDING
        if self.phase == "standing":
            if (
                angle < self.standing_threshold - self.hysteresis
                and movement_direction == "flexing"
            ):
                self.descent_frames += 1
            else:
                self.descent_frames = 0

            if self.descent_frames >= self.transition_frames:
                self.phase = "descending"
                self.bottom_frames = 0
                self.rep_start_angle = (
                    self.standing_reference_angle
                    if self.standing_reference_angle is not None
                    else angle
                )
                self.rep_min_angle = angle
                self.rep_asymmetry_total = 0.0
                self.rep_asymmetry_samples = 0
                self.rep_max_asymmetry = None
                self.rep_min_confidence = frame_confidence

        # 2. DESCENDING -> BOTTOM
        elif self.phase == "descending":
            if angle <= self.bottom_threshold:
                self.bottom_frames += 1
            else:
                self.bottom_frames = 0

            if self.bottom_frames >= self.bottom_confirm_frames:
                self.phase = "bottom"
                self.ascent_frames = 0

            # User returned upright without reaching squat depth.
            elif angle >= self.standing_threshold:
                self._reset_counters()
                self.phase = "standing"

        # 3. BOTTOM -> ASCENDING
        elif self.phase == "bottom":
            if (
                angle > self.bottom_threshold + self.hysteresis
                and movement_direction == "extending"
            ):
                self.ascent_frames += 1
            else:
                self.ascent_frames = 0

            if self.ascent_frames >= self.transition_frames:
                self.phase = "ascending"
                self.standing_frames = 0

        # 4. ASCENDING -> STANDING
        elif self.phase == "ascending":
            if angle >= self.standing_threshold:
                self.standing_frames += 1
            else:
                self.standing_frames = 0

            if self.standing_frames >= self.transition_frames:
                if (
                    self.last_rep_time is None
                    or timestamp - self.last_rep_time >= self.cooldown_seconds
                ):
                    self.repetitions += 1
                    self.last_rep_time = timestamp
                    rep_completed = True

                    standing_angle = self.rep_start_angle
                    bottom_angle = self.rep_min_angle
                    rom = (
                        standing_angle - bottom_angle
                        if standing_angle is not None and bottom_angle is not None
                        else None
                    )
                    average_asymmetry = (
                        self.rep_asymmetry_total / self.rep_asymmetry_samples
                        if self.rep_asymmetry_samples else None
                    )

                    rep_summary = {
                        "repetition": self.repetitions,
                        "standing_knee_angle": round(standing_angle, 1) if standing_angle is not None else None,
                        "lowest_knee_angle": round(bottom_angle, 1) if bottom_angle is not None else None,
                        "range_of_motion": round(rom, 1) if rom is not None else None,
                        "average_knee_angle_asymmetry": round(average_asymmetry, 1) if average_asymmetry is not None else None,
                        "maximum_knee_angle_asymmetry": round(self.rep_max_asymmetry, 1) if self.rep_max_asymmetry is not None else None,
                        "minimum_measurement_confidence": round(self.rep_min_confidence, 2),
                        "depth_threshold": round(float(self.bottom_threshold), 1),
                        "depth_threshold_margin": round(float(self.bottom_threshold - bottom_angle), 1) if bottom_angle is not None else None,
                    }
                    self.last_rep_summary = rep_summary

                self.phase = "standing"
                self._reset_counters()
                self._reset_rep_metrics()

        return {
            "valid": True,
            "phase": self.phase,
            "knee_angle": round(angle, 2),
            "movement": movement_direction,
            "angular_velocity": movement["angular_velocity"],
            "repetitions": self.repetitions,
            "message": self._phase_message(),
            "rep_completed": rep_completed,
            "rep_summary": rep_summary
        }

    def _phase_message(self):
        messages = {
            "standing": "Standing position",
            "descending": "Moving down",
            "bottom": "Squat depth confirmed",
            "ascending": "Moving up"
        }

        return messages.get(self.phase, "Movement detected")

    def _reset_counters(self):
        self.descent_frames = 0
        self.bottom_frames = 0
        self.ascent_frames = 0
        self.standing_frames = 0

    def _result(self, valid, message):
        return {
            "valid": valid,
            "phase": self.phase,
            "repetitions": self.repetitions,
            "message": message
        }

    def _reset_rep_metrics(self):
        self.rep_start_angle = None
        self.rep_min_angle = None
        self.rep_asymmetry_total = 0.0
        self.rep_asymmetry_samples = 0
        self.rep_max_asymmetry = None
        self.rep_min_confidence = 1.0

    def reset(self):
        self.phase = "standing"
        self.repetitions = 0
        self.last_rep_time = None
        self._reset_counters()
        self._reset_rep_metrics()
        self.last_rep_summary = None
        self.movement_analyzer.reset()