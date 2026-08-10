# ZenMux Provider Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add ZenMux (zenmux.ai) as a first-class provider in the free-claude-code gateway.

**Architecture:** A thin provider subclass of `AnthropicMessagesTransport` — same pattern as Wafer, Z.ai. The shared transport handles HTTP, SSE, rate-limiting, error-mapping, and model listing. The provider subclass only supplies headers and the default base URL.

**Tech Stack:** Python 3.14, httpx, Pydantic, pytest

**Provider ID:** `zenmux`
**Version bump:** PATCH (3.4.5 → 3.4.6)
**Default smoke model:** `zenmux/x-ai/grok-4.5-free`

## Global Constraints

- No `from __future__ import annotations` — Python 3.14 native lazy annotations are the project standard.
- No `# type: ignore` or `# ty: ignore` — fix the underlying type issue.
- Top-level imports preferred. Avoid `TYPE_CHECKING`.
- All 5 CI checks must pass: suppressions grep, ruff-format, ruff-check, ty, pytest.
- Run `./scripts/ci.sh` before pushing.
- When editing an existing file, Read it first in the conversation before calling Edit.

---
### Task 1: Create the Zenmux provider package

**Files:**
- Create: `providers/zenmux/__init__.py`
- Create: `providers/zenmux/client.py`

**Interfaces:**
- Consumes: `providers.base.ProviderConfig`, `providers.base.BaseProvider`, `providers.transports.anthropic_messages.AnthropicMessagesTransport`
- Produces: `providers.zenmux.ZenmuxProvider`, `providers.zenmux.ZENMUX_DEFAULT_BASE`

- [ ] **Step 1: Create `providers/zenmux/__init__.py`**

```python
"""ZenMux provider - Anthropic-compatible native transport."""

from providers.defaults import ZENMUX_DEFAULT_BASE

from .client import ZenmuxProvider

__all__ = ["ZENMUX_DEFAULT_BASE", "ZenmuxProvider"]
```

- [ ] **Step 2: Create `providers/zenmux/client.py`**

```python
"""ZenMux provider implementation (native Anthropic-compatible Messages)."""

from typing import Any

from providers.base import ProviderConfig
from providers.defaults import ZENMUX_DEFAULT_BASE
from providers.transports.anthropic_messages import AnthropicMessagesTransport

_ANTHROPIC_VERSION = "2023-06-01"


class ZenmuxProvider(AnthropicMessagesTransport):
    """ZenMux using ``https://zenmux.ai/api/anthropic``."""

    def __init__(self, config: ProviderConfig):
        super().__init__(
            config,
            provider_name="ZENMUX",
            default_base_url=ZENMUX_DEFAULT_BASE,
        )

    def _build_request_body(
        self, request: Any, thinking_enabled: bool | None = None
    ) -> dict:
        """Build native Anthropic Messages request body."""
        return self._build_request_body_with_resolved_thinking(
            request,
            thinking_enabled=self._is_thinking_enabled(request, thinking_enabled),
        )

    def _request_headers(self) -> dict[str, str]:
        return {
            "Accept": "text/event-stream",
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "anthropic-version": _ANTHROPIC_VERSION,
        }

    def _model_list_headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._api_key}"}
```

- [ ] **Step 3: Verify the module imports**

Run:
```bash
uv run python -c "from providers.zenmux import ZenmuxProvider, ZENMUX_DEFAULT_BASE; print('OK')"
```
Expected: `OK` (no ImportError)

- [ ] **Step 4: Commit**

```bash
git add providers/zenmux/
git commit -m "feat(zenmux): create provider package with ZenmuxProvider class"
```

---
### Task 2: Wire provider into the registry

**Files:**
- Edit: `config/provider_catalog.py`
- Edit: `config/settings.py`
- Edit: `providers/defaults.py`
- Edit: `providers/runtime/factory.py`

**Interfaces:**
- Consumes: ProviderID `"zenmux"` (consistent across all files)
- Consumes: Env var `ZENMUX_API_KEY` (credential), `ZENMUX_PROXY` (proxy)
- Produces: `ZENMUX_DEFAULT_BASE` in `config.provider_catalog` and `providers.defaults`

- [ ] **Step 1: Edit `config/provider_catalog.py`**

Read the file first, then:

a) Add the default base URL constant after the `SAMBANOVA_DEFAULT_BASE` line (~line 41):
```python
ZENMUX_DEFAULT_BASE = "https://zenmux.ai/api/anthropic"
```

b) Add the `ProviderDescriptor` entry before `"zai"` (alphabetical insertion in the `PROVIDER_CATALOG` dict, after `"sambanova"`):
```python
    "zenmux": ProviderDescriptor(
        provider_id="zenmux",
        display_name="ZenMux",
        transport_type="anthropic_messages",
        credential_env="ZENMUX_API_KEY",
        credential_attr="zenmux_api_key",
        credential_url="https://zenmux.ai/",
        default_base_url=ZENMUX_DEFAULT_BASE,
        proxy_attr="zenmux_proxy",
        capabilities=("chat", "streaming", "tools", "thinking", "native_anthropic"),
    ),
```

- [ ] **Step 2: Edit `config/settings.py`**

Read the file first, then add two fields. Insert after the SambaNova block (~line 62) and before the Z.ai block (~line 64:

```python
    # ==================== ZenMux Config ====================
    zenmux_api_key: str = Field(default="", validation_alias="ZENMUX_API_KEY")
    zenmux_proxy: str = Field(default="", validation_alias="ZENMUX_PROXY")
```

Also add proxy entry in the per-provider proxy section after `sambanova_proxy` (~line 149):
```python
    zenmux_proxy: str = Field(default="", validation_alias="ZENMUX_PROXY")
```

- [ ] **Step 3: Edit `providers/defaults.py`**

Read the file first, then add the re-export in the import block and the `__all__` tuple:

Add import:
```python
    ZENMUX_DEFAULT_BASE,
```
(alongside the other imports in alphabetical-ish position — after `SAMBANOVA_DEFAULT_BASE`)

Add to `__all__`:
```python
    "ZENMUX_DEFAULT_BASE",
```

- [ ] **Step 4: Edit `providers/runtime/factory.py`**

Read the file first, then:

Add the factory function after `_create_sambanova` (~line 155):
```python
def _create_zenmux(config: ProviderConfig, _settings: Settings) -> BaseProvider:
    from providers.zenmux import ZenmuxProvider

    return ZenmuxProvider(config)
```

Add the factory entry to `PROVIDER_FACTORIES` dict (after `"sambanova"`):
```python
    "zenmux": _create_zenmux,
```

- [ ] **Step 5: Verify the factory can create an instance**

Run:
```bash
uv run python -c "
from config.settings import Settings
from config.provider_catalog import PROVIDER_CATALOG
from providers.runtime import build_provider_config, create_provider
# Verify catalog entry exists
desc = PROVIDER_CATALOG['zenmux']
print(f'Catalog: {desc.provider_id} -> {desc.display_name} ({desc.transport_type})')
"
```
Expected: `Catalog: zenmux -> ZenMux (anthropic_messages)`

- [ ] **Step 6: Commit**

```bash
git add config/provider_catalog.py config/settings.py providers/defaults.py providers/runtime/factory.py
git commit -m "feat(zenmux): wire provider into catalog, settings, defaults, and factory"
```

---
### Task 3: Update .env.example and smoke config

**Files:**
- Edit: `.env.example`
- Edit: `smoke/lib/config.py`

- [ ] **Step 1: Edit `.env.example`**

Read the file first, then:

a) Add credential env var after SambaNova block (~line 77):
```bash
# ZenMux Config (Anthropic-compatible Messages at zenmux.ai/api/anthropic)
ZENMUX_API_KEY=""
```

b) Add proxy env var after SambaNova proxy (~line 167):
```bash
ZENMUX_PROXY=""
```

c) Add smoke model env var after the Cerebras smoke model (~line 129):
```bash
FCC_SMOKE_MODEL_ZENMUX=
```

d) Update the valid providers list comment (~line 96) to include `"zenmux"`:
```
# Valid providers: "nvidia_nim" | "open_router" | ... | "sambanova" | "zenmux" | "cerebras" | ...
```

- [ ] **Step 2: Edit `smoke/lib/config.py`**

Read the file first, then:

a) Add to `PROVIDER_SMOKE_DEFAULT_MODELS` (after `"sambanova"` entry):
```python
    "zenmux": "zenmux/x-ai/grok-4.5-free",
```

b) Add to `has_provider_configuration` method (after sambanova case, before the final `return False`):
```python
        if provider == "zenmux":
            return bool(self.settings.zenmux_api_key.strip())
```

- [ ] **Step 3: Verify smoke config loads**

Run:
```bash
uv run python -c "
from smoke.lib.config import SmokeConfig
# Just verify the module imports and the zenmux default model loads
from smoke.lib.config import PROVIDER_SMOKE_DEFAULT_MODELS
print(f'ZenMux default: {PROVIDER_SMOKE_DEFAULT_MODELS.get(\"zenmux\")}')
"
```
Expected: `ZenMux default: zenmux/x-ai/grok-4.5-free`

- [ ] **Step 4: Commit**

```bash
git add .env.example smoke/lib/config.py
git commit -m "feat(zenmux): add env vars and smoke configuration"
```

---
### Task 4: Write unit tests

**Files:**
- Create: `tests/providers/test_zenmux.py`

- [ ] **Step 1: Create `tests/providers/test_zenmux.py`**

```python
"""Tests for ZenMux native Anthropic Messages provider."""

from contextlib import asynccontextmanager
from typing import Any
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
        self.request = httpx.Request("POST", "https://zenmux.ai/api/anthropic/messages")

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
    assert ZENMUX_DEFAULT_BASE == "https://zenmux.ai/api/anthropic"


def test_init_uses_default_base_url_and_strips_trailing_slash():
    config = ProviderConfig(api_key="sk-zenmux-test-key", base_url=f"{ZENMUX_DEFAULT_BASE}/")
    with patch("httpx.AsyncClient"):
        provider = ZenmuxProvider(config)

    assert provider._api_key == "sk-zenmux-test-key"
    assert provider._base_url == ZENMUX_DEFAULT_BASE
    assert provider._provider_name == "ZENMUX"


def test_request_headers_use_bearer_auth(zenmux_provider):
    headers = zenmux_provider._request_headers()

    assert headers["Authorization"] == "Bearer sk-zenmux-test-key"
    assert headers["Accept"] == "text/event-stream"
    assert headers["Content-Type"] == "application/json"
    assert headers["anthropic-version"] == "2023-06-01"
    assert "x-api-key" not in headers
    assert zenmux_provider._model_list_headers() == {
        "Authorization": "Bearer sk-zenmux-test-key"
    }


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
            request=httpx.Request("GET", "https://zenmux.ai/api/anthropic/models"),
        ),
    ) as mock_get:
        assert await zenmux_provider.list_model_ids() == frozenset(
            {"x-ai/grok-4.5-free", "claude-haiku-4-5"}
        )

    mock_get.assert_awaited_once_with(
        "/models", headers={"Authorization": "Bearer sk-zenmux-test-key"}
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
    assert mock_build.call_args.kwargs["headers"]["Authorization"] == (
        "Bearer sk-zenmux-test-key"
    )


@pytest.mark.asyncio
async def test_stream_non_200_maps_to_anthropic_error_event(zenmux_provider):
    request = MessagesRequest(
        model="x-ai/grok-4.5-free",
        messages=[Message(role="user", content="hi")],
    )
    response = FakeResponse(status_code=500, text="Internal Server Error")

    with (
        patch.object(zenmux_provider._client, "build_request", return_value=MagicMock()),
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
```

- [ ] **Step 2: Run the tests to verify they pass**

Run:
```bash
uv run pytest tests/providers/test_zenmux.py -v --tb=short
```
Expected: All tests PASS

- [ ] **Step 3: Commit**

```bash
git add tests/providers/test_zenmux.py
git commit -m "feat(zenmux): add unit tests for ZenmuxProvider"
```

---
### Task 5: Update frozen catalog order test and bump version

**Files:**
- Edit: `tests/contracts/test_provider_catalog_order.py`
- Edit: `pyproject.toml` (version only)
- Auto-generated: `uv.lock` (via `uv lock`)

- [ ] **Step 1: Edit `tests/contracts/test_provider_catalog_order.py`**

Read the file first, then add `"zenmux"` after `"sambanova"` in `_EXPECTED_PROVIDER_ORDER`:

```python
_EXPECTED_PROVIDER_ORDER: tuple[str, ...] = (
    "nvidia_nim",
    "open_router",
    "gemini",
    "deepseek",
    "mistral",
    "mistral_codestral",
    "opencode",
    "opencode_go",
    "vercel",
    "huggingface",
    "cohere",
    "github_models",
    "wafer",
    "kimi",
    "minimax",
    "cerebras",
    "groq",
    "sambanova",
    "zenmux",   # <-- add here (alphabetical order after sambanova, before fireworks)
    "fireworks",
    "cloudflare",
    "zai",
    "lmstudio",
    "llamacpp",
    "ollama",
)
```

- [ ] **Step 2: Bump pyproject.toml version**

Read the file first, then change:
```
version = "3.4.5"
```
to:
```
version = "3.4.6"
```

- [ ] **Step 3: Update lockfile**

```bash
uv lock
```

- [ ] **Step 4: Verify catalog order test passes**

Run:
```bash
uv run pytest tests/contracts/test_provider_catalog_order.py -v --tb=short
```
Expected: PASS

- [ ] **Step 5: Run full CI check**

```bash
./scripts/ci.sh
```
Expected: All checks pass (suppressions, ruff-format, ruff-check, ty, pytest)

- [ ] **Step 6: Commit**

```bash
git add tests/contracts/test_provider_catalog_order.py pyproject.toml uv.lock
git commit -m "feat(zenmux): update catalog order test and bump 3.4.5 -> 3.4.6"
```
