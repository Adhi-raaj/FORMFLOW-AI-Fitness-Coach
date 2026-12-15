from app.exercises.biceps_curl_analyzer import BicepsCurlAnalyzer


class BicepsCurlService:
    """Extract elbow angles from MediaPipe Pose landmarks and count curls."""

    ARMS = {
        "left": (11, 13, 15),   # shoulder, elbow, wrist
        "right": (12, 14, 16),
    }

    def __init__(self):
        self.analyzers = {
            side: BicepsCurlAnalyzer() for side in self.ARMS
        }
        self.last_coaching = None

    @staticmethod
    def _angle(a, b, c):
        import math
        ba = (a[0] - b[0], a[1] - b[1])
        bc = (c[0] - b[0], c[1] - b[1])
        denominator = math.hypot(*ba) * math.hypot(*bc)
        if denominator == 0:
            return None
        cosine = (ba[0] * bc[0] + ba[1] * bc[1]) / denominator
        cosine = max(-1.0, min(1.0, cosine))
        return math.degrees(math.acos(cosine))

    @staticmethod
    def _point(landmark, width, height):
        if landmark is None:
            return None
        return (float(landmark["x"]) * width, float(landmark["y"]) * height)

    def process_pose(self, pose_result, image_width, image_height, timestamp=None):
        if not pose_result.get("pose_detected", False):
            return self._response(False, "No person detected.")

        landmarks = pose_result.get("landmarks") or []
        if len(landmarks) < 17:
            return self._response(False, "Arm landmarks are unavailable.")

        arm_results = {}
        completed = False

        for side, ids in self.ARMS.items():
            selected = [landmarks[index] for index in ids]
            confidence = min(
                float(point.get("visibility", 0.0))
                for point in selected
            )
            confidence = min(
                confidence,
                *(float(point.get("presence", point.get("visibility", 0.0))) for point in selected)
            )
            points = [self._point(point, image_width, image_height) for point in selected]

            if confidence < 0.65 or any(point is None for point in points):
                result = self.analyzers[side].update(None, confidence, timestamp)
            else:
                angle = self._angle(*points)
                result = self.analyzers[side].update(angle, confidence, timestamp)

            arm_results[side] = result
            completed = completed or result["rep_completed"]

        total_reps = sum(analyzer.repetitions for analyzer in self.analyzers.values())
        active = [
            result for result in arm_results.values()
            if result["elbow_angle"] is not None
        ]
        valid = bool(active)
        average_angle = (
            round(sum(item["elbow_angle"] for item in active) / len(active), 1)
            if active else None
        )

        if not valid:
            coaching = {
                "title": "Bring your arms into view",
                "message": "Keep your shoulders, elbows and wrists visible to the camera.",
                "severity": "guidance",
                "confidence": 0.0,
            }
            message = "Arm measurements are unreliable."
        else:
            low_confidence = any(
                item["elbow_angle"] is None for item in arm_results.values()
            )
            if low_confidence:
                coaching = {
                    "title": "Check your camera position",
                    "message": "One arm is difficult to track. Face the camera and keep both arms visible.",
                    "severity": "guidance",
                    "confidence": 0.0,
                }
            elif completed:
                coaching = {
                    "title": "Nice controlled repetition",
                    "message": "Keep your upper arms steady and lower the weight smoothly.",
                    "severity": "positive",
                    "confidence": 0.85,
                }
            else:
                coaching = {
                    "title": "Keep your elbows steady",
                    "message": "Avoid swinging your torso; move through a comfortable elbow range.",
                    "severity": "guidance",
                    "confidence": 0.8,
                }
            message = "Biceps curl tracking active."

        if coaching["severity"] in ("guidance", "positive"):
            self.last_coaching = coaching

        return {
            "pose_detected": True,
            "exercise": "biceps_curl",
            "valid": valid,
            "phase": self._combined_phase(arm_results),
            "repetitions": total_reps,
            "elbow_angles": {
                side: result["elbow_angle"] for side, result in arm_results.items()
            },
            "arm_repetitions": {
                side: result["repetitions"] for side, result in arm_results.items()
            },
            "arms": arm_results,
            "message": message,
            "coaching": self.last_coaching or coaching,
            "rep_completed": completed,
            "rep_summary": next(
                (result["rep_summary"] for result in arm_results.values()
                 if result["rep_summary"] and result["rep_completed"]),
                None,
            ),
        }

    @staticmethod
    def _combined_phase(results):
        phases = [result["phase"] for result in results.values()]
        if "curling" in phases:
            return "curling"
        if "extended" in phases:
            return "extended"
        return "waiting"

    def _response(self, detected, message):
        return {
            "pose_detected": detected,
            "exercise": "biceps_curl",
            "valid": False,
            "phase": self._combined_phase({
                side: {"phase": analyzer.phase}
                for side, analyzer in self.analyzers.items()
            }),
            "repetitions": sum(a.repetitions for a in self.analyzers.values()),
            "elbow_angles": {"left": None, "right": None},
            "arm_repetitions": {
                side: analyzer.repetitions for side, analyzer in self.analyzers.items()
            },
            "message": message,
            "coaching": self.last_coaching,
            "rep_completed": False,
            "rep_summary": None,
        }

    def reset(self):
        for analyzer in self.analyzers.values():
            analyzer.reset()
        self.last_coaching = None
