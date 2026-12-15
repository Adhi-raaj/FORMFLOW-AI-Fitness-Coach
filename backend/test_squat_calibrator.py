
from app.exercises.squat_calibrator import SquatCalibrator


def test_personalized_calibration():
    calibrator = SquatCalibrator()

    # Three comfortable squat repetitions.
    samples = [
        (175, 125, 0.95),
        (174, 128, 0.92),
        (176, 123, 0.94)
    ]

    for standing, bottom, confidence in samples:
        result = calibrator.add_rep(
            standing,
            bottom,
            confidence
        )
        assert result["accepted"] is True

    assert calibrator.progress["ready"] is True

    result = calibrator.finalize()

    print("Personalized calibration:")
    print(result)

    assert result["samples_used"] == 3
    assert result["bottom_threshold"] == 133.0

    print("PASS: Personalized threshold calculated")


def test_low_confidence_rejected():
    calibrator = SquatCalibrator()

    result = calibrator.add_rep(
        standing_angle=175,
        bottom_angle=125,
        confidence=0.4
    )

    assert result["accepted"] is False
    assert calibrator.progress["completed_reps"] == 0

    print("PASS: Low-confidence sample rejected")


def test_insufficient_movement_rejected():
    calibrator = SquatCalibrator()

    result = calibrator.add_rep(
        standing_angle=175,
        bottom_angle=160,
        confidence=0.95
    )

    assert result["accepted"] is False

    print("PASS: Insufficient movement rejected")


def test_finalize_requires_three_reps():
    calibrator = SquatCalibrator()

    calibrator.add_rep(175, 125, 0.95)
    calibrator.add_rep(175, 128, 0.95)

    try:
        calibrator.finalize()
        assert False, "Expected ValueError"
    except ValueError:
        print("PASS: Incomplete calibration rejected")


def test_reset():
    calibrator = SquatCalibrator()

    calibrator.add_rep(175, 125, 0.95)
    calibrator.reset()

    assert calibrator.progress["completed_reps"] == 0
    assert calibrator.calibration is None

    print("PASS: Calibration reset")


if __name__ == "__main__":
    test_personalized_calibration()
    test_low_confidence_rejected()
    test_insufficient_movement_rejected()
    test_finalize_requires_three_reps()
    test_reset()

    print("\nAll squat calibration tests passed!")
