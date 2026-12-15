import pytest

from app.exercises.biceps_curl_analyzer import BicepsCurlAnalyzer


def test_counts_full_curl_and_extension():
    analyzer = BicepsCurlAnalyzer(smoothing_window=1)
    analyzer.update(170, 0.95, 0.0)
    analyzer.update(70, 0.95, 0.5)
    result = analyzer.update(165, 0.95, 1.0)
    assert result["rep_completed"] is True
    assert result["repetitions"] == 1


def test_partial_curl_is_not_counted():
    analyzer = BicepsCurlAnalyzer(smoothing_window=1)
    analyzer.update(170, 0.95, 0.0)
    analyzer.update(105, 0.95, 0.5)
    result = analyzer.update(165, 0.95, 1.0)
    assert result["rep_completed"] is False
    assert result["repetitions"] == 0


def test_low_confidence_does_not_change_rep_count():
    analyzer = BicepsCurlAnalyzer(smoothing_window=1)
    analyzer.update(170, 0.95, 0.0)
    result = analyzer.update(60, 0.3, 0.5)
    assert result["valid"] is False
    assert result["repetitions"] == 0


def test_requires_starting_extended():
    analyzer = BicepsCurlAnalyzer(smoothing_window=1)
    analyzer.update(70, 0.95, 0.0)
    result = analyzer.update(165, 0.95, 0.5)
    assert result["repetitions"] == 0


def test_reset_clears_state():
    analyzer = BicepsCurlAnalyzer(smoothing_window=1)
    analyzer.update(170, 0.95, 0.0)
    analyzer.update(70, 0.95, 0.5)
    analyzer.update(165, 0.95, 1.0)
    analyzer.reset()
    assert analyzer.repetitions == 0
    assert analyzer.phase == "waiting"


def test_invalid_thresholds_rejected():
    with pytest.raises(ValueError):
        BicepsCurlAnalyzer(extended_threshold=60, flexed_threshold=100)
