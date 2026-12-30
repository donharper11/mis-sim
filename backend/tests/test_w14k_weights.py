"""Boundary checks for the isolated weighting experiment."""
import pytest

from scripts.w14k_weights import blend


@pytest.mark.parametrize("strategic", [0.5, 0.6, 0.7])
@pytest.mark.parametrize("fit", [0, 0.5, 1])
def test_operational_and_strategic_components(strategic, fit):
    match = dict(rate=fit, gains={}, account_use={})
    # A quarter of the baseline comes from outside the supplying application.
    value = blend(strategic, match, "customer_360", 0.4, 0.3)
    assert value == pytest.approx(0.1 + 0.6 * (1 - strategic + strategic * fit))
    assert match["account_use"]["customer_360"] == pytest.approx(0.6 * strategic * fit)
    assert blend(strategic, match, "sales_pipeline", 0.0, 0.7) == 0
    assert blend(strategic, match, "production_execution", 0.9, 0.9) <= 1
