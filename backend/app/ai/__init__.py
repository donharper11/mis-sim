"""Governed, provider-neutral AI teaching-support contracts.

The contracts, grounding guard and orchestrator are read-only and provider-neutral.
Network adapters live in explicit, injected modules (`litellm_provider` and
`textbook`); all tiers remain disabled until application wiring opts in.
"""

from .contracts import (
    GroundingBlockV1,
    GroundingFactV1,
    ProviderRequestV1,
    ProviderResponseV1,
)
from .grounding import GroundingViolation, validate_grounded_text
from .orchestrator import ProviderOrchestrator, ProviderTier
from .policy import PolicyViolation, validate_teaching_output

__all__ = [
    "GroundingBlockV1",
    "GroundingFactV1",
    "GroundingViolation",
    "PolicyViolation",
    "ProviderOrchestrator",
    "ProviderRequestV1",
    "ProviderResponseV1",
    "ProviderTier",
    "validate_grounded_text",
    "validate_teaching_output",
]
