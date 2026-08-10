"""Kimi (Moonshot) provider implementation (native Anthropic-compatible Messages)."""

from typing import Any

import httpx

from providers.base import ProviderConfig
from providers.defaults import KIMI_DEFAULT_BASE
from providers.transports.anthropic_messages import (
    AnthropicMessagesTransport,
    NativeMessagesRequestPolicy,
    build_native_messages_request_body,
)

_ANTHROPIC_VERSION = "2023-06-01"
_MODEL_LIST_URL = "https://api.moonshot.ai/v1/models"
_REQUEST_POLICY = NativeMessagesRequestPolicy(
    provider_name="KIMI",
    extra_body="reject",
    reject_extra_body_message=(
        "Kimi native Messages API does not support extra_body on requests."
    ),
)


class KimiProvider(AnthropicMessagesTransport):
    """Kimi (Moonshot AI) using the native Anthropic-compatible Messages API."""

    def __init__(self, config: ProviderConfig):
        super().__init__(
            config,
            provider_name="KIMI",
            default_base_url=KIMI_DEFAULT_BASE,
        )

    def _build_request_body(
        self, request: Any, thinking_enabled: bool | None = None
    ) -> dict:
        return build_native_messages_request_body(
            request,
            thinking_enabled=self._is_thinking_enabled(request, thinking_enabled),
            policy=_REQUEST_POLICY,
        )

    def _request_headers(self) -> dict[str, str]:
        return {
            "Accept": "text/event-stream",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
            "anthropic-version": _ANTHROPIC_VERSION,
        }

    def _model_list_headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._api_key}"}

    async def _send_model_list_request(self) -> httpx.Response:
        """Moonshot serves its model list from the OpenAI-compatible host,
        not the ``/anthropic`` base used for chat completions."""
        return await self._client.get(
            _MODEL_LIST_URL,
            headers=self._model_list_headers(),
        )
