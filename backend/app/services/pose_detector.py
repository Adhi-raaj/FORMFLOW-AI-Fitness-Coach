
import cv2
import mediapipe as mp

from pathlib import Path


class PoseDetector:
    """Detects human body landmarks using MediaPipe Pose Landmarker."""

    def __init__(self):
        self.model_path = (
            Path(__file__).resolve().parents[2]
            / "models"
            / "pose_landmarker_lite.task"
        )

        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Pose model not found: {self.model_path}"
            )

        options = mp.tasks.vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(
                model_asset_path=str(self.model_path)
            ),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_poses=1,
            min_pose_detection_confidence=0.5,
            min_pose_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )

        self.landmarker = (
            mp.tasks.vision.PoseLandmarker.create_from_options(options)
        )

    def detect(self, frame_bgr, timestamp_ms):
        """
        Process one BGR video frame.

        Returns normalized image landmarks and world landmarks.
        """

        if frame_bgr is None or frame_bgr.size == 0:
            raise ValueError("Invalid video frame")

        frame_rgb = cv2.cvtColor(
            frame_bgr,
            cv2.COLOR_BGR2RGB
        )

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=frame_rgb
        )

        result = self.landmarker.detect_for_video(
            mp_image,
            timestamp_ms
        )

        if not result.pose_landmarks:
            return {
                "pose_detected": False,
                "landmarks": [],
                "world_landmarks": []
            }

        landmarks = []

        for index, point in enumerate(result.pose_landmarks[0]):
            landmarks.append({
                "id": index,
                "x": float(point.x),
                "y": float(point.y),
                "z": float(point.z),
                "visibility": float(point.visibility),
                "presence": float(point.presence),
            })

        world_landmarks = []

        for index, point in enumerate(result.pose_world_landmarks[0]):
            world_landmarks.append({
                "id": index,
                "x": float(point.x),
                "y": float(point.y),
                "z": float(point.z),
            })

        return {
            "pose_detected": True,
            "landmarks": landmarks,
            "world_landmarks": world_landmarks
        }

    def close(self):
        self.landmarker.close()

