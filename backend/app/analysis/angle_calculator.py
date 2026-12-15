
import math
from typing import Optional


class AngleCalculator:
    """
    Calculates joint angles using three 2D or 3D points.

    The angle is measured at the middle point B.
    """

    @staticmethod
    def calculate_angle(
        point_a: dict,
        point_b: dict,
        point_c: dict
    ) -> Optional[float]:
        """
        Calculate angle ABC in degrees.

        Returns None if the points are invalid or
        either vector has zero length.
        """

        try:
            ax, ay = float(point_a["x"]), float(point_a["y"])
            bx, by = float(point_b["x"]), float(point_b["y"])
            cx, cy = float(point_c["x"]), float(point_c["y"])

            vector_ba = (ax - bx, ay - by)
            vector_bc = (cx - bx, cy - by)

            magnitude_ba = math.hypot(*vector_ba)
            magnitude_bc = math.hypot(*vector_bc)

            if magnitude_ba == 0 or magnitude_bc == 0:
                return None

            dot_product = (
                vector_ba[0] * vector_bc[0]
                + vector_ba[1] * vector_bc[1]
            )

            cosine = dot_product / (
                magnitude_ba * magnitude_bc
            )

            # Protect against floating-point rounding errors.
            cosine = max(-1.0, min(1.0, cosine))

            angle = math.degrees(math.acos(cosine))

            return round(angle, 2)

        except (KeyError, TypeError, ValueError, OverflowError):
            return None

    @staticmethod
    def calculate_joint_angle(
        landmarks: dict,
        point_a_id: int,
        point_b_id: int,
        point_c_id: int
    ) -> Optional[float]:
        """Calculate an angle using landmark IDs."""

        try:
            point_a = landmarks[point_a_id]
            point_b = landmarks[point_b_id]
            point_c = landmarks[point_c_id]

            return AngleCalculator.calculate_angle(
                point_a,
                point_b,
                point_c
            )

        except (KeyError, TypeError):
            return None
