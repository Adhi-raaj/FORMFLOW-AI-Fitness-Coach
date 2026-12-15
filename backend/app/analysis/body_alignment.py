
from app.analysis.angle_calculator import AngleCalculator


class BodyAlignmentAnalyzer:
    """
    Extracts body geometry measurements from processed
    MediaPipe landmarks.

    MediaPipe landmark IDs:
    11,12 = shoulders
    13,14 = elbows
    15,16 = wrists
    23,24 = hips
    25,26 = knees
    27,28 = ankles
    """

    # Landmark IDs
    LEFT_SHOULDER = 11
    RIGHT_SHOULDER = 12

    LEFT_ELBOW = 13
    RIGHT_ELBOW = 14

    LEFT_WRIST = 15
    RIGHT_WRIST = 16

    LEFT_HIP = 23
    RIGHT_HIP = 24

    LEFT_KNEE = 25
    RIGHT_KNEE = 26

    LEFT_ANKLE = 27
    RIGHT_ANKLE = 28

    @staticmethod
    def midpoint(point_a, point_b):
        """Calculate midpoint between two landmarks."""

        return {
            "x": (point_a["x"] + point_b["x"]) / 2,
            "y": (point_a["y"] + point_b["y"]) / 2
        }

    @staticmethod
    def difference(value_a, value_b):
        """Absolute difference between two measurements."""

        if value_a is None or value_b is None:
            return None

        return round(abs(value_a - value_b), 2)

    def analyze(self, processed_data):
        landmarks = processed_data.get("landmarks", {})

        def angle(a, b, c):
            return AngleCalculator.calculate_joint_angle(
                landmarks, a, b, c
            )

        # Knee angles
        left_knee = angle(
            self.LEFT_HIP,
            self.LEFT_KNEE,
            self.LEFT_ANKLE
        )

        right_knee = angle(
            self.RIGHT_HIP,
            self.RIGHT_KNEE,
            self.RIGHT_ANKLE
        )

        # Hip angles
        left_hip = angle(
            self.LEFT_SHOULDER,
            self.LEFT_HIP,
            self.LEFT_KNEE
        )

        right_hip = angle(
            self.RIGHT_SHOULDER,
            self.RIGHT_HIP,
            self.RIGHT_KNEE
        )

        # Elbow angles
        left_elbow = angle(
            self.LEFT_SHOULDER,
            self.LEFT_ELBOW,
            self.LEFT_WRIST
        )

        right_elbow = angle(
            self.RIGHT_SHOULDER,
            self.RIGHT_ELBOW,
            self.RIGHT_WRIST
        )

        # Shoulder and hip midpoints
        required_for_torso = [
            self.LEFT_SHOULDER,
            self.RIGHT_SHOULDER,
            self.LEFT_HIP,
            self.RIGHT_HIP
        ]

        torso_inclination = None

        if all(i in landmarks for i in required_for_torso):
            shoulder_mid = self.midpoint(
                landmarks[self.LEFT_SHOULDER],
                landmarks[self.RIGHT_SHOULDER]
            )

            hip_mid = self.midpoint(
                landmarks[self.LEFT_HIP],
                landmarks[self.RIGHT_HIP]
            )

            dx = shoulder_mid["x"] - hip_mid["x"]
            dy = shoulder_mid["y"] - hip_mid["y"]

            # Angle relative to vertical.
            # 0 degrees means an upright torso.
            import math

            torso_inclination = round(
                math.degrees(math.atan2(abs(dx), abs(dy))),
                2
            )

        return {
            "joint_angles": {
                "left_knee": left_knee,
                "right_knee": right_knee,
                "left_hip": left_hip,
                "right_hip": right_hip,
                "left_elbow": left_elbow,
                "right_elbow": right_elbow
            },
            "body_alignment": {
                "torso_inclination": torso_inclination,
                "knee_angle_asymmetry": self.difference(
                    left_knee,
                    right_knee
                ),
                "hip_angle_asymmetry": self.difference(
                    left_hip,
                    right_hip
                )
            },
            "measurement_status": {
                "valid_landmarks": processed_data.get("valid_count", 0),
                "pose_valid": processed_data.get("is_valid", False)
            }
        }
