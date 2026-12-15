
from collections import deque
from statistics import median

from app.analysis.landmark_processor import LandmarkProcessor
from app.analysis.body_alignment import BodyAlignmentAnalyzer
from app.exercises.squat_analyzer import SquatAnalyzer
from app.exercises.squat_calibrator import SquatCalibrator
from app.coaching.squat_coach import SquatCoach


class SquatService:
    """Connects pose detection, squat analysis and calibration."""

    KNEE_LANDMARKS = {
        "left": (23, 25, 27),
        "right": (24, 26, 28)
    }

    def __init__(self):
        self.landmark_processor = LandmarkProcessor(
            confidence_threshold=0.5
        )

        self.alignment_analyzer = BodyAlignmentAnalyzer()
        self.squat_analyzer = SquatAnalyzer()
        self.calibrator = SquatCalibrator(required_reps=3)
        self.squat_coach = SquatCoach()

        self.calibration_active = False
        self.calibration_complete = False

        self.standing_history = deque(maxlen=30)
        self.standing_angle = None

        self.rep_in_progress = False
        self.rep_min_angle = None
        self.rep_confidence = 1.0

    def start_calibration(self):
        """Start collecting three comfortable squat repetitions."""

        self.calibrator.reset()
        self.squat_analyzer.reset()

        self.calibration_active = True
        self.calibration_complete = False

        self.standing_history.clear()
        self.standing_angle = None

        self.rep_in_progress = False
        self.rep_min_angle = None
        self.rep_confidence = 1.0

        return {
            "status": "calibrating",
            "completed_reps": 0,
            "required_reps": 3,
            "message": "Stand upright to begin calibration."
        }

    def cancel_calibration(self):
        """Cancel calibration without changing the existing threshold."""

        self.calibration_active = False
        self.rep_in_progress = False
        self.rep_min_angle = None
        self.standing_history.clear()

        return {
            "status": "cancelled",
            "message": "Calibration cancelled."
        }

    @staticmethod
    def _get_landmark(landmarks, landmark_id):
        return landmarks.get(
            landmark_id,
            landmarks.get(str(landmark_id))
        )

    def _get_knee_confidence(self, processed_data, side):
        landmarks = processed_data["landmarks"]
        landmark_ids = self.KNEE_LANDMARKS[side]

        values = []

        for landmark_id in landmark_ids:
            landmark = self._get_landmark(
                landmarks, landmark_id
            )

            if landmark is None:
                return 0.0

            visibility = landmark.get("visibility", 0.0)
            presence = landmark.get("presence", 0.0)

            values.append(min(visibility, presence))

        return min(values)

    def _process_calibration(
        self,
        knee_angle,
        confidence
    ):
        """
        Observe a comfortable squat cycle.

        Calibration uses movement relative to the user's
        standing angle, not the normal workout depth threshold.
        """

        if not self.rep_in_progress:
            # Establish a standing baseline before starting.
            if self.standing_angle is None:
                self.standing_history.append(knee_angle)

                if len(self.standing_history) >= 10:
                    self.standing_angle = median(
                        self.standing_history
                    )

                return {
                    "status": "calibrating",
                    "completed_reps": 0,
                    "required_reps": 3,
                    "message": "Stand upright and remain still."
                }

            # Start tracking when the user begins bending.
            if knee_angle < self.standing_angle - 8:
                self.rep_in_progress = True
                self.rep_min_angle = knee_angle
                self.rep_confidence = confidence

                return {
                    "status": "calibrating",
                    "completed_reps": len(self.calibrator.samples),
                    "required_reps": 3,
                    "message": "Squat detected. Continue comfortably."
                }

            # Slowly update the standing baseline between reps.
            self.standing_history.append(knee_angle)
            self.standing_angle = median(self.standing_history)

        else:
            # Track the lowest angle during the repetition.
            if knee_angle < self.rep_min_angle:
                self.rep_min_angle = knee_angle

            self.rep_confidence = min(
                self.rep_confidence,
                confidence
            )

            range_of_motion = (
                self.standing_angle - self.rep_min_angle
            )

            # Complete the calibration repetition on return to standing.
            if knee_angle >= self.standing_angle - 5:
                result = self.calibrator.add_rep(
                    standing_angle=self.standing_angle,
                    bottom_angle=self.rep_min_angle,
                    confidence=self.rep_confidence
                )

                self.rep_in_progress = False
                self.rep_min_angle = None
                self.rep_confidence = 1.0

                if result["accepted"]:
                    completed = len(self.calibrator.samples)

                    if completed >= 3:
                        calibration = self.calibrator.finalize()

                        self.squat_analyzer.set_bottom_threshold(
                            calibration["bottom_threshold"]
                        )

                        self.calibration_active = False
                        self.calibration_complete = True

                        return {
                            "status": "completed",
                            "completed_reps": completed,
                            "required_reps": 3,
                            "message": "Personalized calibration complete.",
                            "calibration": calibration
                        }

                    return {
                        "status": "calibrating",
                        "completed_reps": completed,
                        "required_reps": 3,
                        "message": (
                            f"Good. {3 - completed} more "
                            "comfortable squat(s)."
                        )
                    }

                return {
                    "status": "calibrating",
                    "completed_reps": len(self.calibrator.samples),
                    "required_reps": 3,
                    "message": result["message"]
                }

        return {
            "status": "calibrating",
            "completed_reps": len(self.calibrator.samples),
            "required_reps": 3,
            "message": "Calibration in progress."
        }

    def process_pose(
        self,
        pose_result,
        image_width,
        image_height,
        timestamp=None
    ):
        if not pose_result.get("pose_detected", False):
            return {
                "pose_detected": False,
                "valid": False,
                "phase": self.squat_analyzer.phase,
                "repetitions": self.squat_analyzer.repetitions,
                "message": "No person detected."
            }

        raw_landmarks = pose_result.get("landmarks", [])

        processed_data = self.landmark_processor.process(
            raw_landmarks,
            image_width,
            image_height
        )

        if not processed_data["is_valid"]:
            return {
                "pose_detected": True,
                "valid": False,
                "phase": self.squat_analyzer.phase,
                "repetitions": self.squat_analyzer.repetitions,
                "valid_landmarks": processed_data["valid_count"],
                "message": "Not enough reliable body landmarks."
            }

        alignment = self.alignment_analyzer.analyze(
            processed_data
        )

        joint_angles = alignment["joint_angles"]

        measurements = {
            "left_knee": joint_angles.get("left_knee"),
            "right_knee": joint_angles.get("right_knee"),
            "left_knee_confidence": self._get_knee_confidence(
                processed_data, "left"
            ),
            "right_knee_confidence": self._get_knee_confidence(
                processed_data, "right"
            )
        }

        valid_measurements = [
            (
                measurements[f"{side}_knee"],
                measurements[f"{side}_knee_confidence"]
            )
            for side in ("left", "right")
            if (
                measurements[f"{side}_knee"] is not None
                and measurements[f"{side}_knee_confidence"] >= 0.70
            )
        ]

        if not valid_measurements:
            return {
                "pose_detected": True,
                "valid": False,
                "phase": self.squat_analyzer.phase,
                "repetitions": self.squat_analyzer.repetitions,
                "message": "Knee measurements are unreliable."
            }

        knee_angle = sum(
            angle for angle, _ in valid_measurements
        ) / len(valid_measurements)

        confidence = min(
            value for _, value in valid_measurements
        )

        if self.calibration_active:
            calibration_result = self._process_calibration(
                knee_angle,
                confidence
            )

            return {
                "pose_detected": True,
                "valid": True,
                "phase": self.squat_analyzer.phase,
                "repetitions": self.squat_analyzer.repetitions,
                "knee_angles": {
                    "left": joint_angles.get("left_knee"),
                    "right": joint_angles.get("right_knee")
                },
                "knee_confidence": {
                    "left": round(
                        measurements["left_knee_confidence"], 3
                    ),
                    "right": round(
                        measurements["right_knee_confidence"], 3
                    )
                },
                "calibration": calibration_result,
                "body_alignment": alignment["body_alignment"],
                "valid_landmarks": processed_data["valid_count"]
            }

        measurements["knee_angle_asymmetry"] = alignment["body_alignment"].get(
            "knee_angle_asymmetry"
        )

        squat_result = self.squat_analyzer.update(
            measurements,
            timestamp=timestamp
        )

        coaching = self.squat_coach.evaluate(
            valid=squat_result["valid"],
            phase=squat_result["phase"],
            knee_angle=knee_angle,
            knee_confidence=confidence,
            left_knee_confidence=measurements["left_knee_confidence"],
            right_knee_confidence=measurements["right_knee_confidence"],
            knee_angle_asymmetry=alignment["body_alignment"].get(
                "knee_angle_asymmetry"
            ),
            calibrated=self.calibration_complete,
            bottom_threshold=getattr(
                self.squat_analyzer, "bottom_threshold", None
            ),
        )

        return {
            "pose_detected": True,
            "valid": squat_result["valid"],
            "phase": squat_result["phase"],
            "repetitions": squat_result["repetitions"],
            "message": squat_result["message"],
            "coaching": coaching,
            "rep_completed": squat_result.get("rep_completed", False),
            "rep_summary": squat_result.get("rep_summary"),
            "knee_angles": {
                "left": joint_angles.get("left_knee"),
                "right": joint_angles.get("right_knee")
            },
            "knee_confidence": {
                "left": round(
                    measurements["left_knee_confidence"], 3
                ),
                "right": round(
                    measurements["right_knee_confidence"], 3
                )
            },
            "body_alignment": alignment["body_alignment"],
            "valid_landmarks": processed_data["valid_count"]
        }

    def reset(self):
        self.squat_coach.reset()
        self.squat_analyzer.reset()
        self.calibrator.reset()

        self.calibration_active = False
        self.calibration_complete = False

        self.standing_history.clear()
        self.standing_angle = None

        self.rep_in_progress = False
        self.rep_min_angle = None
        self.rep_confidence = 1.0
