
from app.analysis.angle_calculator import AngleCalculator
from app.analysis.landmark_processor import LandmarkProcessor


def test_right_angle():
    a = {"x": 0, "y": 0}
    b = {"x": 0, "y": 1}
    c = {"x": 1, "y": 1}

    angle = AngleCalculator.calculate_angle(a, b, c)

    assert angle == 90.0
    print("PASS: Right angle =", angle)


def test_straight_angle():
    a = {"x": 0, "y": 0}
    b = {"x": 1, "y": 0}
    c = {"x": 2, "y": 0}

    angle = AngleCalculator.calculate_angle(a, b, c)

    assert angle == 180.0
    print("PASS: Straight angle =", angle)


def test_acute_angle():
    a = {"x": 0, "y": 0}
    b = {"x": 0, "y": 1}
    c = {"x": 1, "y": 0}

    angle = AngleCalculator.calculate_angle(a, b, c)

    assert angle == 45.0
    print("PASS: Acute angle =", angle)


def test_zero_length_vector():
    a = {"x": 1, "y": 1}
    b = {"x": 1, "y": 1}
    c = {"x": 2, "y": 2}

    angle = AngleCalculator.calculate_angle(a, b, c)

    assert angle is None
    print("PASS: Zero-length vector handled")


def test_landmark_processing():
    processor = LandmarkProcessor(confidence_threshold=0.5)

    landmarks = []

    for i in range(33):
        landmarks.append({
            "id": i,
            "x": 0.5,
            "y": 0.5,
            "z": 0.0,
            "visibility": 0.9,
            "presence": 0.9
        })

    # Make one landmark unreliable.
    landmarks[25]["visibility"] = 0.2

    result = processor.process(
        landmarks,
        image_width=640,
        image_height=480
    )

    assert result["valid_count"] == 32
    assert 25 not in result["landmarks"]
    assert result["landmarks"][11]["x"] == 320

    print("PASS: Landmark processing")
    print("Valid landmarks:", result["valid_count"])


if __name__ == "__main__":
    test_right_angle()
    test_straight_angle()
    test_acute_angle()
    test_zero_length_vector()
    test_landmark_processing()

    print("\nAll geometry tests passed!")
