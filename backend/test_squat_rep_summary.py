from app.exercises.squat_analyzer import SquatAnalyzer


def test_completed_rep_emits_summary():
    analyzer = SquatAnalyzer(smoothing_factor=1.0)
    angles = [175, 150, 95, 85, 90, 110, 125, 165, 175, 175]
    final_result = None

    for index, angle in enumerate(angles):
        final_result = analyzer.update(
            {
                "left_knee": angle,
                "right_knee": angle,
                "left_knee_confidence": 0.95,
                "right_knee_confidence": 0.95,
                "knee_angle_asymmetry": 2.0,
            },
            timestamp=1.0 + index * 0.1,
        )

    assert analyzer.repetitions == 1
    assert final_result["rep_completed"] is True
    summary = final_result["rep_summary"]
    assert summary["repetition"] == 1
    assert summary["range_of_motion"] > 0
    assert summary["lowest_knee_angle"] == 85.0
    assert summary["average_knee_angle_asymmetry"] == 2.0
    assert summary["minimum_measurement_confidence"] == 0.95


def test_incomplete_rep_does_not_emit_summary():
    analyzer = SquatAnalyzer(smoothing_factor=1.0)
    angles = [175, 150, 95, 150, 165, 175, 175]

    results = []
    for index, angle in enumerate(angles):
        results.append(
            analyzer.update(
                {"left_knee": angle, "right_knee": angle},
                timestamp=1.0 + index * 0.1,
            )
        )

    assert analyzer.repetitions == 0
    assert all(result.get("rep_summary") is None for result in results)
