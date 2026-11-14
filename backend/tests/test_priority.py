from app.services.classifier import parse_classification
from app.services.priority import compute_priority, level_for


def test_score_is_bounded_and_explained():
    p = compute_priority("road", 5, 20, 30, 7, 1.0)
    assert 0 <= p["score"] <= 100
    assert abs(sum(p["explain"].values()) - p["score"]) < 0.5
    assert p["level"] == "critical"


def test_more_severe_scores_higher():
    lo = compute_priority("road", 1, 1, 0)["score"]
    hi = compute_priority("road", 5, 1, 0)["score"]
    assert hi > lo


def test_more_reports_and_age_raise_score():
    base = compute_priority("garbage", 2, 1, 0)["score"]
    assert compute_priority("garbage", 2, 8, 0)["score"] > base
    assert compute_priority("garbage", 2, 1, 7)["score"] > base


def test_fix_immediately_needs_real_severity():
    # old, much-reported but harmless: must not be "critical"
    assert compute_priority("road", 2, 50, 60, 7, 1.0)["level"] != "critical"
    assert compute_priority("road", 5, 50, 60, 7, 1.0)["level"] == "critical"


def test_levels():
    assert level_for(75) == "critical"
    assert level_for(60) == "high"
    assert level_for(45) == "medium"
    assert level_for(5) == "low"


def test_parse_classification_tolerant_and_safe():
    ok = parse_classification('sure: {"category":"road","severity":9,"description":"pothole","confidence":0.9}')
    assert ok.category == "road" and ok.severity == 5
    assert parse_classification("not json").category == "unclear"
    assert parse_classification('{"category":"aliens"}').category == "unclear"
