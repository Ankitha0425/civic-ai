"""Explainable priority score. Pure functions, no I/O."""
import math

CATEGORY_WEIGHT = {
    "road": 0.9,
    "drainage": 0.9,
    "water_supply": 0.8,
    "streetlight": 0.7,
    "garbage": 0.5,
    "other": 0.3,
    "unclear": 0.3,
}

W_SEVERITY, W_CATEGORY, W_COUNT, W_AGE, W_POI = 0.35, 0.25, 0.15, 0.15, 0.10

# "critical" (Fix immediately) additionally requires a safety-relevant severity (>= 4),
# so an old but harmless issue is never labelled "fix immediately".
CRITICAL_MIN_SEVERITY = 4


def level_for(score: float) -> str:
    if score >= 70:
        return "critical"
    if score >= 55:
        return "high"
    if score >= 38:
        return "medium"
    return "low"


def compute_priority(
    category: str,
    severity: int,
    report_count: int,
    age_days: float,
    sla_days: float = 7.0,
    poi_proximity: float = 0.0,
) -> dict:
    """poi_proximity in [0,1]: 1 = right next to a school/hospital (not wired up yet)."""
    sev_i = max(1, min(5, severity))
    sev = sev_i / 5
    cat = CATEGORY_WEIGHT.get(category, 0.3)
    count = min(1.0, math.log2(1 + max(1, report_count)) / 3)
    age = min(1.0, max(0.0, age_days) / (2 * sla_days))  # saturates at twice the SLA
    poi = max(0.0, min(1.0, poi_proximity))

    terms = {
        "severity": W_SEVERITY * sev,
        "category": W_CATEGORY * cat,
        "report_count": W_COUNT * count,
        "age_vs_sla": W_AGE * age,
        "poi_proximity": W_POI * poi,
    }
    score = round(100 * sum(terms.values()), 1)
    level = level_for(score)
    if level == "critical" and sev_i < CRITICAL_MIN_SEVERITY:
        level = "high"
    return {
        "score": score,
        "level": level,
        "explain": {k: round(100 * v, 1) for k, v in terms.items()},
    }
