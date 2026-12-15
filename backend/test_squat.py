from app.exercises.squat_analyzer import SquatAnalyzer


def feed_angles(analyzer, angles):
    results = []

    for index, angle in enumerate(angles):
        result = analyzer.update(
            {
                "left_knee": angle,
                "right_knee": angle
            },
            timestamp=1.0 + index * 0.1
        )
        results.append(result)

        print(
            f"Angle: {angle} | "
            f"Phase: {result['phase']} | "
            f"Reps: {result['repetitions']}"
        )

    return results



def test_complete_squat():
    analyzer = SquatAnalyzer(smoothing_factor=1.0)

    # Two frames at squat depth, followed by
    # confirmed ascent and return to standing.
    angles = [175, 150, 95, 85, 90, 110, 125, 165, 175, 175]

    feed_angles(analyzer, angles)

    assert analyzer.repetitions == 1
    print("PASS: Complete squat counted exactly once")



def test_incomplete_squat():
    analyzer = SquatAnalyzer(smoothing_factor=1.0)

    # Reaches neither confirmed squat depth nor a valid full cycle.
    angles = [175, 150, 95, 150, 165, 175, 175]
    feed_angles(analyzer, angles)

    assert analyzer.repetitions == 0
    print("PASS: Incomplete squat rejected")


def test_single_noisy_bottom_frame():
    analyzer = SquatAnalyzer(smoothing_factor=1.0)

    # Only one frame reaches the bottom threshold.
    angles = [175, 150, 95, 150, 165, 175, 175]
    feed_angles(analyzer, angles)

    assert analyzer.repetitions == 0
    print("PASS: Single noisy bottom frame rejected")


def test_low_confidence():
    analyzer = SquatAnalyzer()

    result = analyzer.update({
        "left_knee": 80,
        "right_knee": 85,
        "left_knee_confidence": 0.2,
        "right_knee_confidence": 0.3
    }, timestamp=1.0)

    assert result["valid"] is False
    assert analyzer.repetitions == 0

    print("PASS: Low-confidence measurements rejected")


def test_reset():
    analyzer = SquatAnalyzer()
    analyzer.repetitions = 3

    analyzer.reset()

    assert analyzer.repetitions == 0
    assert analyzer.phase == "standing"

    print("PASS: Reset works correctly")


if __name__ == "__main__":
    test_complete_squat()
    test_incomplete_squat()
    test_single_noisy_bottom_frame()
    test_low_confidence()
    test_reset()

    print("\nAll robust squat tests passed!")