
from app.services.squat_service import SquatService


def feed_calibration_rep(service, bottom_angle=140):
    """Simulate one comfortable squat cycle."""

    service._process_calibration(160, 0.95)
    service._process_calibration(bottom_angle, 0.95)
    return service._process_calibration(175, 0.95)


def test_automatic_calibration():
    service = SquatService()

    service.start_calibration()

    # Establish standing baseline using 10 frames.
    for _ in range(10):
        service._process_calibration(175, 0.95)

    assert service.standing_angle == 175

    # Complete three comfortable repetitions.
    feed_calibration_rep(service, 140)
    feed_calibration_rep(service, 140)
    result = feed_calibration_rep(service, 140)

    print("Final calibration result:")
    print(result)

    assert result["status"] == "completed"
    assert result["completed_reps"] == 3
    assert service.calibration_complete is True

    threshold = service.squat_analyzer.bottom_threshold

    assert threshold == 148.0

    print("PASS: Three repetitions automatically calibrated")
    print(f"PASS: Personalized threshold = {threshold} degrees")


def test_shallow_comfortable_squat():
    service = SquatService()

    service.start_calibration()

    for _ in range(10):
        service._process_calibration(175, 0.95)

    feed_calibration_rep(service, 145)
    feed_calibration_rep(service, 145)
    result = feed_calibration_rep(service, 145)

    assert result["status"] == "completed"
    assert service.squat_analyzer.bottom_threshold == 150.0

    print("PASS: Comfortable shallower squats accepted")


def test_low_confidence_rep_rejected():
    service = SquatService()

    service.start_calibration()

    for _ in range(10):
        service._process_calibration(175, 0.95)

    service._process_calibration(160, 0.95)
    service._process_calibration(140, 0.95)

    # Return to standing with insufficient confidence.
    result = service._process_calibration(175, 0.40)

    assert result["status"] == "calibrating"
    assert len(service.calibrator.samples) == 0

    print("PASS: Low-confidence calibration repetition rejected")


def test_cancel_calibration():
    service = SquatService()

    service.start_calibration()
    result = service.cancel_calibration()

    assert result["status"] == "cancelled"
    assert service.calibration_active is False

    print("PASS: Calibration cancellation works")


if __name__ == "__main__":
    test_automatic_calibration()
    test_shallow_comfortable_squat()
    test_low_confidence_rep_rejected()
    test_cancel_calibration()

    print("\nAll automatic calibration tests passed!")
