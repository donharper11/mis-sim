"""Application wiring for the approved local LiteLLM provider fleet.

All tiers remain disabled by default.  Operators opt in through the AI_*
environment variables; the gateway URL and model aliases are non-secret routing
configuration.  API keys, when the gateway requires one, come only from the
runtime environment and are never stored in the repository.
"""

from __future__ import annotations

from typing import Any

from .litellm_provider import LiteLLMProvider
from .orchestrator import ProviderOrchestrator, ProviderTier


def _tier_specs(settings: Any) -> tuple[tuple[str, str, str | None, bool, str | None, int, str | None], ...]:
    return (
        (
            "primary",
            settings.AI_PRIMARY_PROVIDER,
            settings.AI_PRIMARY_MODEL,
            settings.AI_PRIMARY_ENABLED,
            settings.AI_PRIMARY_URL,
            settings.AI_PRIMARY_TIMEOUT_MS,
            getattr(settings, "AI_PRIMARY_API_KEY", None),
        ),
        (
            "fallback",
            settings.AI_FALLBACK_PROVIDER,
            settings.AI_FALLBACK_MODEL,
            settings.AI_FALLBACK_ENABLED,
            settings.AI_FALLBACK_URL,
            settings.AI_FALLBACK_TIMEOUT_MS,
            getattr(settings, "AI_FALLBACK_API_KEY", None),
        ),
        (
            "local",
            settings.AI_LOCAL_PROVIDER,
            settings.AI_LOCAL_MODEL,
            settings.AI_LOCAL_ENABLED,
            settings.AI_LOCAL_URL,
            settings.AI_LOCAL_TIMEOUT_MS,
            getattr(settings, "AI_LOCAL_API_KEY", None),
        ),
    )


def build_orchestrator(settings: Any | None = None) -> ProviderOrchestrator:
    """Build the fixed three-tier chain against LiteLLM purpose aliases.

    Even when a tier is enabled, the provider map is constructed here so that
    each tier can carry its own endpoint/model adapter.  When no tier is
    enabled, ``ProviderOrchestrator`` makes zero calls and returns the governed
    disabled status with the caller's authored fallback.
    """
    if settings is None:
        from app.config import settings as configured

        settings = configured
    tiers: list[ProviderTier] = []
    providers: dict[str, LiteLLMProvider] = {}
    for name, provider, model, enabled, endpoint, timeout_ms, api_key in _tier_specs(settings):
        tier = ProviderTier(
            name=name,
            provider=provider,
            model=model,
            enabled=bool(enabled),
            endpoint=endpoint,
            timeout_ms=timeout_ms,
        )
        tiers.append(tier)
        if provider == "litellm" and endpoint:
            providers[name] = LiteLLMProvider(
                base_url=endpoint,
                model=model or "tutor",
                api_key=api_key,
            )
    return ProviderOrchestrator(providers=providers, tiers=tiers)
