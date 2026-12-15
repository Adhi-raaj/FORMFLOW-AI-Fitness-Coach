"""Extract side-view body alignment and track forearm-plank sessions."""
import math
from app.exercises.forearm_plank_analyzer import ForearmPlankAnalyzer


class ForearmPlankService:
    SIDES = {"left": (11, 23, 25, 27), "right": (12, 24, 26, 28)}

    def __init__(self):
        self.analyzer = ForearmPlankAnalyzer()
        self.last_coaching = None

    @staticmethod
    def _point(landmark, width, height):
        if landmark is None:
            return None
        return float(landmark["x"]) * width, float(landmark["y"]) * height

    @staticmethod
    def _angle(a, b, c):
        ba = (a[0]-b[0], a[1]-b[1])
        bc = (c[0]-b[0], c[1]-b[1])
        denominator = math.hypot(*ba) * math.hypot(*bc)
        if denominator == 0:
            return None
        cosine = (ba[0]*bc[0] + ba[1]*bc[1]) / denominator
        return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))

    @classmethod
    def _measure(cls, points):
        shoulder, hip, knee, ankle = points
        hip_angle = cls._angle(shoulder, hip, ankle)
        if hip_angle is None:
            return None
        dx, dy = ankle[0]-shoulder[0], ankle[1]-shoulder[1]
        length = math.hypot(dx, dy)
        if length == 0:
            return None
        line_angle = abs(math.degrees(math.atan2(dy, dx)))
        line_angle = min(line_angle, 180.0-line_angle)
        cross = abs(dx*(shoulder[1]-hip[1]) - (shoulder[0]-hip[0])*dy)
        deviation = cross / (length*length)
        return {
            "hip_angle": hip_angle,
            "hip_angle_error": abs(180.0-hip_angle),
            "body_line_angle": line_angle,
            "hip_deviation_ratio": deviation,
        }

    def process_pose(self, pose_result, image_width, image_height, timestamp=None):
        if not pose_result.get("pose_detected", False):
            return self._unavailable("No person detected.", timestamp)
        landmarks = pose_result.get("landmarks") or []
        if len(landmarks) < 29:
            return self._unavailable("Body landmarks are unavailable.", timestamp)

        candidates = []
        for side, indices in self.SIDES.items():
            selected = [landmarks[i] for i in indices]
            confidence = min(
                min(float(p.get("visibility", 0.0)),
                    float(p.get("presence", p.get("visibility", 0.0))))
                for p in selected
            )
            points = [self._point(p, image_width, image_height) for p in selected]
            measurements = (self._measure(points)
                if confidence >= self.analyzer.min_confidence and all(p is not None for p in points)
                else None)
            candidates.append((confidence, side, measurements))

        confidence, side, measurements = max(candidates, key=lambda item: item[0])
        result = self.analyzer.update(measurements, confidence, timestamp)
        coaching, message = self._coaching(result, confidence)
        if coaching["severity"] in ("guidance", "positive"):
            self.last_coaching = coaching
        return {
            "pose_detected": True, "exercise": "forearm_plank",
            "selected_side": side, **result, "message": message,
            "coaching": self.last_coaching or coaching,
        }

    def _coaching(self, result, confidence):
        if result["phase"] == "holding":
            return ({
                "title": "Strong plank position",
                "message": "Keep breathing steadily and maintain the same controlled body alignment.",
                "severity": "positive", "confidence": confidence,
            }, "Valid plank hold.")
        if result["phase"] == "adjust_position":
            if result.get("body_line_angle") is not None and result["body_line_angle"] > self.analyzer.max_body_line_angle:
                title = "Keep your body more horizontal"
                detail = "Adjust your position so your shoulders, hips and ankles form a more horizontal line."
            else:
                title = "Adjust your hip alignment"
                detail = "Gently adjust your hips until your shoulders, hips and ankles stay in a straight line."
            return ({"title": title, "message": detail,
                     "severity": "guidance", "confidence": confidence},
                    "Hold paused while you adjust your position.")
        return ({
            "title": "Move into a side-on position",
            "message": "Keep your shoulder, hip, knee and ankle visible. A side view gives more useful alignment measurements.",
            "severity": "guidance", "confidence": 0.0,
        }, "Plank measurements are unavailable.")

    def _unavailable(self, message, timestamp=None):
        result = self.analyzer.update(None, 0.0, timestamp)
        return {
            "pose_detected": False, "exercise": "forearm_plank",
            **result, "message": message, "coaching": self.last_coaching,
        }

    def reset(self):
        self.analyzer.reset()
        self.last_coaching = None
