from app.exercises.forearm_plank_analyzer import ForearmPlankAnalyzer

def good():
    return {"hip_angle": 178.0, "hip_angle_error": 2.0,
            "body_line_angle": 3.0, "hip_deviation_ratio": 0.01}

def test_valid_plank_accumulates_hold_time():
    a = ForearmPlankAnalyzer()
    a.update(good(), .95, 1.0)
    r = a.update(good(), .95, 1.1)
    assert r["valid"] and r["phase"] == "holding"
    assert r["hold_duration_seconds"] == 0.1
    assert r["stability_score"] is not None

def test_invalid_alignment_pauses_and_resets_continuous_hold():
    a = ForearmPlankAnalyzer()
    a.update(good(), .95, 1.0)
    a.update(good(), .95, 1.1)
    bad = {**good(), "hip_angle_error": 35.0}
    r = a.update(bad, .95, 1.2)
    assert not r["valid"] and r["current_hold_seconds"] == 0.0
    assert r["hold_duration_seconds"] == 0.1

def test_hold_resumes_after_alignment_is_restored():
    a = ForearmPlankAnalyzer()
    a.update(good(), .95, 1.0)
    a.update(good(), .95, 1.1)
    a.update({**good(), "hip_angle_error": 35.0}, .95, 1.2)
    a.update(good(), .95, 1.3)
    r = a.update(good(), .95, 1.4)
    assert r["hold_duration_seconds"] == 0.2
    assert r["best_hold_seconds"] == 0.1

def test_low_confidence_does_not_count_time():
    a = ForearmPlankAnalyzer()
    a.update(good(), .4, 1.0)
    r = a.update(good(), .4, 2.0)
    assert not r["valid"] and r["hold_duration_seconds"] == 0.0

def test_large_frame_gap_is_not_counted():
    a = ForearmPlankAnalyzer()
    a.update(good(), .95, 1.0)
    r = a.update(good(), .95, 2.0)
    assert r["hold_duration_seconds"] == 0.0

def test_reset_clears_hold_metrics():
    a = ForearmPlankAnalyzer()
    a.update(good(), .95, 1.0)
    a.update(good(), .95, 1.1)
    a.reset()
    r = a.update(None, 0.0, 1.2)
    assert r["hold_duration_seconds"] == 0.0
    assert r["current_hold_seconds"] == 0.0
    assert r["stability_score"] is None
