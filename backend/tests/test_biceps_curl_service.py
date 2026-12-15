from app.services.biceps_curl_service import BicepsCurlService


def _landmark(x, y, visibility=0.95):
    return {
        "x": x, "y": y, "z": 0.0,
        "visibility": visibility, "presence": visibility,
    }


def test_missing_pose_returns_safe_unavailable_measurements():
    service = BicepsCurlService()
    result = service.process_pose(
        {"pose_detected": False}, 640, 480, timestamp=0.0
    )
    assert result["valid"] is False
    assert result["repetitions"] == 0


def test_calculates_elbow_angles_for_both_arms():
    service = BicepsCurlService()
    landmarks = [_landmark(0.5, 0.5) for _ in range(33)]
    # Both arms are straight: shoulder -> elbow -> wrist.
    landmarks[11] = _landmark(0.2, 0.3)
    landmarks[13] = _landmark(0.2, 0.5)
    landmarks[15] = _landmark(0.2, 0.7)
    landmarks[12] = _landmark(0.8, 0.3)
    landmarks[14] = _landmark(0.8, 0.5)
    landmarks[16] = _landmark(0.8, 0.7)

    result = service.process_pose(
        {"pose_detected": True, "landmarks": landmarks},
        640, 480, timestamp=0.0,
    )
    assert result["valid"] is True
    assert result["elbow_angles"]["left"] == 180.0
    assert result["elbow_angles"]["right"] == 180.0
