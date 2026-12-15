import pytest

from app.exercises.forearm_plank_analyzer import ForearmPlankAnalyzer


def make_measurements(hip_error=19.3, line_angle=7.4, deviation=0.08):
    return {
        "hip_angle": 180.0 - hip_error,
        "hip_angle_error": hip_error,
        "body_line_angle": line_angle,
        "hip_deviation_ratio": deviation,
    }


def test_moderately_aligned_valid_hold_is_not_scored_near_zero():
    analyzer = ForearmPlankAnalyzer()
    result = None
    for index in range(8):
        result = analyzer.update(make_measurements(), 0.95, timestamp=index * 0.1)

    assert result["valid"] is True
    assert 65 <= result["stability_score"] <= 80
    assert result["alignment_score"] is not None
    assert result["consistency_score"] == 100.0


def test_consistent_alignment_scores_higher_than_fluctuating_alignment():
    steady = ForearmPlankAnalyzer()
    variable = ForearmPlankAnalyzer()
    steady_result = variable_result = None

    for index in range(10):
        steady_result = steady.update(make_measurements(10, 5, 0.03), 0.95, timestamp=index * 0.1)
        values = (8, 18) if index % 2 == 0 else (18, 8)
        variable_result = variable.update(
            make_measurements(values[0], values[1], 0.03), 0.95, timestamp=index * 0.1
        )

    assert steady_result["stability_score"] > variable_result["stability_score"]
    assert variable_result["consistency_score"] < steady_result["consistency_score"]


def test_invalid_pose_does_not_add_to_stability_window():
    analyzer = ForearmPlankAnalyzer()
    valid = analyzer.update(make_measurements(10, 5, 0.03), 0.95, timestamp=0.0)
    invalid = analyzer.update(None, 0.0, timestamp=0.1)

    assert valid["stability_score"] is not None
    assert invalid["stability_score"] == valid["stability_score"]
    assert invalid["valid"] is False


def test_completed_session_summary_keeps_score_components():
    analyzer = ForearmPlankAnalyzer(session_end_delay=0.2)
    analyzer.update(make_measurements(10, 5, 0.03), 0.95, timestamp=0.0)
    analyzer.update(make_measurements(10, 5, 0.03), 0.95, timestamp=0.1)
    result = analyzer.update(None, 0.0, timestamp=0.2)
    result = analyzer.update(None, 0.0, timestamp=0.5)

    assert result["session_completed"] is True
    assert result["session_summary"]["stability_score"] is not None
    assert result["session_summary"]["alignment_score"] is not None
    assert result["session_summary"]["consistency_score"] is not None
