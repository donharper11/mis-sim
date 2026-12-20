"""Competitive causal model prototype (not wired into production)."""

from .loader import load_pack
from .model import (  # noqa: F401
    DecisionError,
    SectionState,
    FirmState,
    new_section,
    run_round,
    run_section,
)

__all__ = [
    "DecisionError", "FirmState", "SectionState", "load_pack", "new_section",
    "run_round", "run_section",
]
