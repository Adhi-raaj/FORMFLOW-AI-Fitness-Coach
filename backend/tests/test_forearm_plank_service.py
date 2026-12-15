from app.services.forearm_plank_service import ForearmPlankService

def lm(x, y, confidence=.95):
    return {"x": x, "y": y, "visibility": confidence, "presence": confidence}

def test_no_pose_returns_safe_unavailable_result():
    s = ForearmPlankService()
    r = s.process_pose({"pose_detected": False}, 640, 480, 1.0)
    assert not r["valid"] and r["hold_duration_seconds"] == 0.0

def test_side_view_plank_landmarks_are_measured():
    s = ForearmPlankService()
    points = [lm(.5, .5) for _ in range(33)]
    points[11], points[23], points[25], points[27] = (
        lm(.20, .40), lm(.50, .40), lm(.65, .42), lm(.80, .40))
    for i in (12, 24, 26, 28):
        points[i] = lm(.5, .5, .2)
    r = s.process_pose({"pose_detected": True, "landmarks": points}, 640, 480, 1.0)
    assert r["selected_side"] == "left"
    assert r["hip_angle"] is not None and r["body_line_angle"] is not None
    assert r["phase"] == "holding"

def test_reset_clears_service_state():
    s = ForearmPlankService()
    s.reset()
    assert s.analyzer.total_hold_seconds == 0.0
    assert s.last_coaching is None
