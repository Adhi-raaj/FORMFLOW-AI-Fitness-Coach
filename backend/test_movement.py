
from app.analysis.movement_analyzer import MovementAnalyzer


def test_smoothing():
    analyzer = MovementAnalyzer(smoothing_factor=0.3)

    first = analyzer.update("left_knee", 180, 1.0)
    second = analyzer.update("left_knee", 100, 1.1)

    assert first["smoothed_angle"] == 180
    assert second["smoothed_angle"] == 156

    print("PASS: Exponential smoothing")


def test_flexion():
    analyzer = MovementAnalyzer()

    analyzer.update("left_knee", 170, 1.0)
    result = analyzer.update("left_knee", 150, 1.1)

    assert result["movement"] == "flexing"

    print("PASS: Flexion detection")


def test_extension():
    analyzer = MovementAnalyzer()

    analyzer.update("left_knee", 120, 1.0)
    result = analyzer.update("left_knee", 150, 1.1)

    assert result["movement"] == "extending"

    print("PASS: Extension detection")


def test_stable():
    analyzer = MovementAnalyzer()

    analyzer.update("left_knee", 150, 1.0)
    result = analyzer.update("left_knee", 150, 1.1)

    assert result["movement"] == "stable"

    print("PASS: Stable movement detection")


def test_reset():
    analyzer = MovementAnalyzer()

    analyzer.update("left_knee", 150, 1.0)
    analyzer.reset("left_knee")

    assert "left_knee" not in analyzer.smoothed_angles

    print("PASS: Joint reset")


if __name__ == "__main__":
    test_smoothing()
    test_flexion()
    test_extension()
    test_stable()
    test_reset()

    print("\nAll movement tests passed!")
