"""One-plant market for a single student firm in the opt-in control profile."""

from copy import deepcopy
from math import isclose


def calibrate(block, count):
    """Resize only the solo market, preserving the segment mix and growth curves."""
    if count != 1:
        return block
    solo = deepcopy(block)
    constants = solo["constants"]
    target = constants["plant"]["capacity0"]
    segments = solo["segments"]
    total = sum(segment["base_units"] for segment in segments)
    if not isclose(total, target, rel_tol=1e-12):
        for segment in segments:
            segment["base_units"] *= target / total
    # Generic openings have no named-profile incumbent adjustment. At 0.45
    # their opening share is close to the 60% target used for named firms.
    constants["market"]["incumbent_affinity"] = 0.45
    return solo
