
from app.analysis.landmark_processor import LandmarkProcessor
from app.analysis.body_alignment import BodyAlignmentAnalyzer


def create_test_landmarks():
    landmarks = []

    # Default positions for all 33 landmarks.
    for i in range(33):
        landmarks.append({
            "id": i,
            "x": 0.5,
            "y": 0.5,
            "z": 0.0,
            "visibility": 0.95,
            "presence": 0.95
        })

    # Shoulders
    landmarks[11].update({"x": 0.4, "y": 0.2})
    landmarks[12].update({"x": 0.6, "y": 0.2})

    # Elbows
    landmarks[13].update({"x": 0.3, "y": 0.3})
    landmarks[14].update({"x": 0.7, "y": 0.3})

    # Wrists
    landmarks[15].update({"x": 0.2, "y": 0.4})
    landmarks[16].update({"x": 0.8, "y": 0.4})

    # Hips
    landmarks[23].update({"x": 0.4, "y": 0.5})
    landmarks[24].update({"x": 0.6, "y": 0.5})

    # Knees
    landmarks[25].update({"x": 0.4, "y": 0.7})
    landmarks[26].update({"x": 0.6, "y": 0.7})

    # Ankles
    landmarks[27].update({"x": 0.4, "y": 0.9})
    landmarks[28].update({"x": 0.6, "y": 0.9})

    return landmarks


def test_alignment():
    processor = LandmarkProcessor()
    analyzer = BodyAlignmentAnalyzer()

    landmarks = create_test_landmarks()

    processed = processor.process(
        landmarks,
        image_width=640,
        image_height=480
    )

    result = analyzer.analyze(processed)

    angles = result["joint_angles"]
    alignment = result["body_alignment"]

    assert angles["left_knee"] is not None
    assert angles["right_knee"] is not None

    assert angles["left_hip"] is not None
    assert angles["right_hip"] is not None

    assert angles["left_elbow"] is not None
    assert angles["right_elbow"] is not None

    assert alignment["torso_inclination"] is not None

    assert alignment["knee_angle_asymmetry"] == 0.0
    assert alignment["hip_angle_asymmetry"] == 0.0

    print("Joint angles:")
    for name, value in angles.items():
        print(f"{name}: {value} degrees")

    print("\nBody alignment:")
    for name, value in alignment.items():
        print(f"{name}: {value}")

    print("\nAll alignment tests passed!")


if __name__ == "__main__":
    test_alignment()
