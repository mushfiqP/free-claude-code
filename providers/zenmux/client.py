"""ZenMux provider implementation (native Anthropic-compatible Messages)."""

from providers.base import ProviderConfig
from providers.defaults import ZENMUX_DEFAULT_BASE
from providers.transports.anthropic_messages import AnthropicMessagesTransport

_ANTHROPIC_VERSION = "2023-06-01"


class ZenmuxProvider(AnthropicMessagesTransport):
    """ZenMux using ``https://zenmux.ai/api/anthropic/v1``."""

    def __init__(self, config: ProviderConfig):
        super().__init__(
            config,
            provider_name="ZENMUX",
            default_base_url=ZENMUX_DEFAULT_BASE,
        )

    def _request_headers(self) -> dict[str, str]:
        return {
            "Accept": "text/event-stream",
            "x-api-key": self._api_key,
            "Content-Type": "application/json",
            "anthropic-version": _ANTHROPIC_VERSION,
        }

    def _model_list_headers(self) -> dict[str, str]:
        return {"x-api-key": self._api_key}
