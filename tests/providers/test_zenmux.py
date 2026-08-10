"""Tests for ZenMux native Anthropic Messages provider."""

from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from api.models.anthropic import Message, MessagesRequest, Tool
from config.constants import ANTHROPIC_DEFAULT_MAX_OUTPUT_TOKENS
from core.anthropic.stream_contracts import parse_sse_text
from providers.base import ProviderConfig
from providers.zenmux import ZENMUX_DEFAULT_BASE, ZenmuxProvider
from tests.stream_contract import assert_canonical_stream_error_envelope


class FakeResponse:
    def __init__(self, *, status_code=200, lines=None, text=""):
        self.status_code = status_code
        self._lines = lines or []
        self._text = text
        self.is_closed = False
        self.headers = httpx.Headers()
        self.request = httpx.Request(
            "POST", "https://zenmux.ai/api/anthropic/v1/messages"
        )

    async def aiter_lines(self):
        for line in self._lines:
            yield line

    async def aclose(self):
        self.is_closed = True

    async def aiter_bytes(self, chunk_size: int = 65_536):
        data = self._text.encode("utf-8")
        for offset in range(0, len(data), chunk_size):
            yield data[offset : offset + chunk_size]

    def raise_for_status(self):
        response = httpx.Response(
            self.status_code,
            request=self.request,
            text=self._text,
        )
        response.raise_for_status()


@pytest.fixture
def zenmux_config():
    return ProviderConfig(
        api_key="sk-zenmux-test-key",
        base_url=ZENMUX_DEFAULT_BASE,
        rate_limit=10,
        rate_window=60,
    )


@pytest.fixture(autouse=True)
def mock_rate_limiter():
    @asynccontextmanager
    async def _slot():
        yield

    with patch(
        "providers.transports.anthropic_messages.transport.GlobalRateLimiter"
    ) as mock:
        instance = mock.get_scoped_instance.return_value

        async def _passthrough(fn, *args, **kwargs):
            return await fn(*args, **kwargs)

        instance.execute_with_retry = AsyncMock(side_effect=_passthrough)
        instance.concurrency_slot.side_effect = _slot
        yield instance


@pytest.fixture
def zenmux_provider(zenmux_config):
    return ZenmuxProvider(zenmux_config)


def test_default_base_url():
    assert ZENMUX_DEFAULT_BASE == "https://zenmux.ai/api/anthropic/v1"


def test_init_uses_default_base_url_and_strips_trailing_slash():
    config = ProviderConfig(
        api_key="sk-zenmux-test-key", base_url=f"{ZENMUX_DEFAULT_BASE}/"
    )
    with patch("httpx.AsyncClient"):
        provider = ZenmuxProvider(config)

    assert provider._api_key == "sk-zenmux-test-key"
    assert provider._base_url == ZENMUX_DEFAULT_BASE
    assert provider._provider_name == "ZENMUX"


def test_request_headers_use_x_api_key_auth(zenmux_provider):
    headers = zenmux_provider._request_headers()

    assert headers["x-api-key"] == "sk-zenmux-test-key"
    assert headers["Accept"] == "text/event-stream"
    assert headers["Content-Type"] == "application/json"
    assert headers["anthropic-version"] == "2023-06-01"
    assert "Authorization" not in headers
    assert zenmux_provider._model_list_headers() == {"x-api-key": "sk-zenmux-test-key"}


def test_build_request_body_native_shape_and_defaults(zenmux_provider):
    request = MessagesRequest.model_validate(
        {
            "model": "x-ai/grok-4.5-free",
            "messages": [Message(role="user", content="Hello")],
            "tools": [
                Tool(
                    name="echo",
                    description="Echo input",
                    input_schema={"type": "object", "properties": {}},
                )
            ],
            "thinking": {"type": "enabled", "budget_tokens": 2048},
        }
    )

    body = zenmux_provider._build_request_body(request)

    assert body["model"] == "x-ai/grok-4.5-free"
    assert body["messages"][0]["role"] == "user"
    assert body["tools"][0]["name"] == "echo"
    assert body["thinking"] == {"type": "enabled", "budget_tokens": 2048}
    assert body["max_tokens"] == ANTHROPIC_DEFAULT_MAX_OUTPUT_TOKENS
    assert body["stream"] is True


def test_build_request_body_drops_reasoning_effort_none(zenmux_provider):
    request = MessagesRequest.model_validate(
        {
            "model": "x-ai/grok-4.5-free",
            "messages": [{"role": "user", "content": "Explore the codebase."}],
            "reasoning_effort": "none",
        }
    )

    body = zenmux_provider._build_request_body(request)

    assert "reasoning_effort" not in body


@pytest.mark.asyncio
async def test_lists_models_from_openai_compatible_models_endpoint(zenmux_provider):
    with patch.object(
        zenmux_provider._client,
        "get",
        new_callable=AsyncMock,
        return_value=httpx.Response(
            200,
            json={
                "object": "list",
                "data": [
                    {"id": "x-ai/grok-4.5-free", "object": "model"},
                    {"id": "claude-haiku-4-5", "object": "model"},
                ],
            },
            request=httpx.Request("GET", "https://zenmux.ai/api/anthropic/v1/models"),
        ),
    ) as mock_get:
        assert await zenmux_provider.list_model_ids() == frozenset(
            {"x-ai/grok-4.5-free", "claude-haiku-4-5"}
        )

    mock_get.assert_awaited_once_with(
        "/models", headers={"x-api-key": "sk-zenmux-test-key"}
    )


@pytest.mark.asyncio
async def test_stream_uses_post_messages_path(zenmux_provider):
    request = MessagesRequest(
        model="x-ai/grok-4.5-free",
        messages=[Message(role="user", content="hi")],
    )
    response = FakeResponse(
        lines=[
            "event: message_start",
            'data: {"type":"message_start"}',
            "",
            "event: message_stop",
            'data: {"type":"message_stop"}',
            "",
        ]
    )

    with (
        patch.object(
            zenmux_provider._client, "build_request", return_value=MagicMock()
        ) as mock_build,
        patch.object(
            zenmux_provider._client,
            "send",
            new_callable=AsyncMock,
            return_value=response,
        ),
    ):
        events = [event async for event in zenmux_provider.stream_response(request)]

    assert [event.event for event in parse_sse_text("".join(events))] == [
        "message_start",
        "message_stop",
    ]
    assert response.is_closed
    assert mock_build.call_args.args[:2] == ("POST", "/messages")
    assert mock_build.call_args.kwargs["headers"]["x-api-key"] == ("sk-zenmux-test-key")


@pytest.mark.asyncio
async def test_stream_non_200_maps_to_anthropic_error_event(zenmux_provider):
    request = MessagesRequest(
        model="x-ai/grok-4.5-free",
        messages=[Message(role="user", content="hi")],
    )
    response = FakeResponse(status_code=500, text="Internal Server Error")

    with (
        patch.object(
            zenmux_provider._client, "build_request", return_value=MagicMock()
        ),
        patch.object(
            zenmux_provider._client,
            "send",
            new_callable=AsyncMock,
            return_value=response,
        ),
    ):
        events = [
            event
            async for event in zenmux_provider.stream_response(
                request, request_id="REQ_ZENMUX"
            )
        ]

    assert response.is_closed
    assert_canonical_stream_error_envelope(
        events, user_message_substr="Provider API request failed"
    )
    assert "REQ_ZENMUX" in "".join(events)
