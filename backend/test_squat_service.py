
from app.services.squat_service import SquatService


def create_test_landmarks():
    """Create a synthetic 33-landmark standing pose."""

    landmarks = []

    for landmark_id in range(33):
        landmarks.append({
            "id": landmark_id,
            "x": 0.5,
            "y": 0.5,
            "z": 0.0,
            "visibility": 0.95,
            "presence": 0.95
        })

    # Shoulders
    landmarks[11]["x"], landmarks[11]["y"] = 0.40, 0.20
    landmarks[12]["x"], landmarks[12]["y"] = 0.60, 0.20

    # Left hip, knee and ankle
    landmarks[23]["x"], landmarks[23]["y"] = 0.40, 0.40
    landmarks[25]["x"], landmarks[25]["y"] = 0.40, 0.55
    landmarks[27]["x"], landmarks[27]["y"] = 0.40, 0.75

    # Right hip, knee and ankle
    landmarks[24]["x"], landmarks[24]["y"] = 0.60, 0.40
    landmarks[26]["x"], landmarks[26]["y"] = 0.60, 0.55
    landmarks[28]["x"], landmarks[28]["y"] = 0.60, 0.75

    return landmarks


def test_standing_pose():
    service = SquatService()

    pose_result = {
        "pose_detected": True,
        "landmarks": create_test_landmarks()
    }

    result = service.process_pose(
        pose_result,
        image_width=640,
        image_height=480,
        timestamp=1.0
    )

    print("Service output:")
    print(result)

    assert result["pose_detected"] is True
    assert result["valid"] is True
    assert result["phase"] == "standing"
    assert result["repetitions"] == 0

    print("PASS: Standing pose processed successfully")


def test_missing_pose():
    service = SquatService()

    result = service.process_pose(
        {"pose_detected": False, "landmarks": []},
        image_width=640,
        image_height=480,
        timestamp=1.0
    )

    assert result["pose_detected"] is False
    assert result["repetitions"] == 0

    print("PASS: Missing pose handled correctly")


if __name__ == "__main__":
    test_standing_pose()
    test_missing_pose()

    print("\nAll SquatService tests passed!")
