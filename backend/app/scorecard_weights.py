"""Perspective weights in whole percentages on decisions, fractions in results."""

LOCK_ROUND = 3
MIN_WEIGHT = 10
MAX_WEIGHT = 40
ERROR = f"Use whole percentages from {MIN_WEIGHT}% to {MAX_WEIGHT}% totaling 100%."
GROUPS = ("financial", "customer", "internal", "learning")


def valid(weights):
    return (
        isinstance(weights, dict)
        and set(weights) == set(GROUPS)
        and all(type(v) is int and MIN_WEIGHT <= v <= MAX_WEIGHT for v in weights.values())
        and sum(weights.values()) == 100
    )


def fractions(weights, defaults):
    if not valid(weights):
        raise ValueError(ERROR)
    return {k: weights[k] / 100 for k in defaults}


def company_card(record, defaults):
    """Older rounds stored team weights directly on the competitive result."""
    return record.get("company_scorecard") or {
        "weights": record.get("perspective_weights", defaults),
        "score": record["firm_score"],
    }
