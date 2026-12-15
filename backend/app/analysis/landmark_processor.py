
from typing import Optional


class LandmarkProcessor:
    """
    Validates and processes MediaPipe pose landmarks.

    MediaPipe provides normalized image coordinates:
    x, y, z, visibility and presence.
    """

    def __init__(self, confidence_threshold: float = 0.5):
        if not 0 <= confidence_threshold <= 1:
            raise ValueError("Confidence threshold must be between 0 and 1.")

        self.confidence_threshold = confidence_threshold

    def is_reliable(self, landmark: dict) -> bool:
        """Check whether a landmark has sufficient confidence."""

        if not isinstance(landmark, dict):
            return False

        visibility = landmark.get("visibility", 0.0)
        presence = landmark.get("presence", 0.0)

        try:
            visibility = float(visibility)
            presence = float(presence)
        except (TypeError, ValueError):
            return False

        return (
            0 <= visibility <= 1
            and 0 <= presence <= 1
            and visibility >= self.confidence_threshold
            and presence >= self.confidence_threshold
        )

    def process(
        self,
        landmarks: list,
        image_width: int,
        image_height: int
    ) -> dict:
        """
        Validate landmarks and convert normalized coordinates
        into pixel coordinates.
        """

        if image_width <= 0 or image_height <= 0:
            raise ValueError("Image dimensions must be positive.")

        if len(landmarks) != 33:
            raise ValueError(
                f"Expected 33 landmarks, received {len(landmarks)}."
            )

        processed = {}

        for landmark in landmarks:
            if not isinstance(landmark, dict):
                continue

            landmark_id = landmark.get("id")

            if not isinstance(landmark_id, int):
                continue

            if not 0 <= landmark_id < 33:
                continue

            if not self.is_reliable(landmark):
                continue

            try:
                x = float(landmark["x"])
                y = float(landmark["y"])
                z = float(landmark["z"])
            except (KeyError, TypeError, ValueError):
                continue

            if not all(map(
                lambda value: value == value
                and abs(value) != float("inf"),
                (x, y, z)
            )):
                continue

            processed[landmark_id] = {
                "x": x * image_width,
                "y": y * image_height,
                "z": z,
                "visibility": float(landmark["visibility"]),
                "presence": float(landmark["presence"]),
            }

        return {
            "landmarks": processed,
            "valid_count": len(processed),
            "total_count": 33,
            "is_valid": len(processed) >= 11
        }

    @staticmethod
    def get_landmark(
        processed_data: dict,
        landmark_id: int
    ) -> Optional[dict]:
        """Retrieve a processed landmark by its MediaPipe ID."""

        return processed_data.get("landmarks", {}).get(landmark_id)
