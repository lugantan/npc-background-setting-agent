from  rules import apply_affinity_delta, evaluate_behavior_mode


def test_evaluate_behavior_mode_thresholds():
    assert evaluate_behavior_mode(70) == "friendly"
    assert evaluate_behavior_mode(69) == "neutral"
    assert evaluate_behavior_mode(40) == "neutral"
    assert evaluate_behavior_mode(39) == "hostile"


def test_apply_affinity_delta_clamps_to_bounds():
    assert apply_affinity_delta(95, 10) == 100
    assert apply_affinity_delta(5, -10) == 0
    assert apply_affinity_delta(50, 5) == 55
