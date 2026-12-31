"""Perspective weights in whole percentages on decisions, fractions in results."""

LOCK_ROUND = 3
GROUPS = ("financial", "customer", "internal", "learning")


def valid(weights):
    return (
        isinstance(weights, dict)
        and set(weights) == set(GROUPS)
        and all(type(v) is int and 0 <= v <= 100 for v in weights.values())
        and sum(weights.values()) == 100
    )


def fractions(weights, defaults):
    if not valid(weights):
        raise ValueError("Use four whole percentages totaling 100.")
    return {k: weights[k] / 100 for k in defaults}
