# ZenMux Provider Integration Design

**Date:** 2026-07-09
**Status:** Draft
**Author:** Claude Code (brainstorming → spec)
**Provider ID:** `zenmux`

---

## 1. Overview

Add [ZenMux](https://zenmux.ai/) — an enterprise LLM API gateway with an Anthropic-compatible Messages endpoint at `https://zenmux.ai/api/anthropic` — as a first-class provider in the free-claude-code gateway.

---

## 2. Architecture

ZenMux follows the same pattern as Wafer and Z.ai: a thin provider subclass of `AnthropicMessagesTransport` that supplies provider-specific headers and delegates all HTTP, SSE, rate-limiting, error-mapping, and streaming logic to the shared transport.

```
  Claude Code
       │
       ▼
  free-claude-code gateway
       │
       ├── config/provider_catalog.py  ← "zenmux" descriptor
       ├── config/settings.py          ← zenmux_api_key, zenmux_proxy
       ├── providers/zenmux/           ← adapter (this PR)
       ├── providers/runtime/factory   ← _create_zenmux()
       ├── smoke/lib/config.py         ← default model, credential check
       └── .env.example                ← env vars
       │
       ▼
  ZenMux API  (https://zenmux.ai/api/anthropic)
       │
       ▼
  200+ upstream models
```

### Files Changed

| File | Action | Lines |
|---|---|---|
| `providers/zenmux/__init__.py` | Create | ~8 |
| `providers/zenmux/client.py` | Create | ~50 |
| `config/provider_catalog.py` | Edit | +`ZENMUX_DEFAULT_BASE`, +`ProviderDescriptor` |
| `config/settings.py` | Edit | +`zenmux_api_key`, +`zenmux_proxy` |
| `providers/defaults.py` | Edit | +`ZENMUX_DEFAULT_BASE` re-export |
| `providers/runtime/factory.py` | Edit | +`_create_zenmux()` + dict entry |
| `.env.example` | Edit | +`ZENMUX_API_KEY`, `ZENMUX_PROXY`, `FCC_SMOKE_MODEL_ZENMUX` |
| `smoke/lib/config.py` | Edit | +default model, +`has_provider_configuration` |
| `tests/providers/test_zenmux.py` | Create | unit tests |
| `tests/contracts/test_provider_catalog_order.py` | Edit | +`"zenmux"` |

---

## 3. Provider Client

### Transport

`AnthropicMessagesTransport` — shared base for providers whose upstream speaks native Anthropic Messages SSE format. Handles:

- HTTP client (httpx.AsyncClient with per-provider timeouts/proxy)
- Rate limiting (token-bucket + concurrency cap)
- Streaming (SSE line parsing, event transformation, error injection)
- Model listing (OpenAI-compatible `/models` endpoint)
- Error mapping (HTTP status → typed ProviderError)

### ZenmuxProvider

```python
class ZenmuxProvider(AnthropicMessagesTransport):
    """ZenMux using ``https://zenmux.ai/api/anthropic``."""

    def __init__(self, config: ProviderConfig):
        super().__init__(
            config,
            provider_name="ZENMUX",
            default_base_url=ZENMUX_DEFAULT_BASE,
        )

    def _request_headers(self) -> dict[str, str]:
        return {
            "Accept": "text/event-stream",
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "anthropic-version": "2023-06-01",
        }

    def _model_list_headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._api_key}"}
```

**Design decisions:**

- **No custom `_build_request_body`.** The inherited default builds a native Anthropic Messages body with `extra_body="drop"` policy. This is the safest starting point — if ZenMux supports provider-specific extra fields, we can switch to `extra_body="merge_validated"` in a follow-up.
- **No custom SSE transform.** The inherited `_new_stream_state` returns `NativeSseBlockPolicyState()` (line mode) which handles standard content block start/delta/stop events. No OpenRouter-style terminal `done` event to filter.
- **No custom model-list filtering.** The inherited `_extract_model_ids_from_model_list_payload` parses OpenAI-compatible `{"data": [{"id": "...", ...}]}` responses and advertises all returned models. If ZenMux returns non-chat models we want to exclude, add OpenRouter-style filtering later.

### Credential

The ZenMux API key (`sk-ai-v1-...`) is configured via `ZENMUX_API_KEY` env var and sent as `Authorization: Bearer <key>`.

---

## 4. Catalog & Settings

### ProviderDescriptor

```python
ZENMUX_DEFAULT_BASE = "https://zenmux.ai/api/anthropic"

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
)
```

### Placement in Catalog Order

Insert after `"cerebras"` and before `"groq"` (alphabetical by provider_id), updating the frozen test order:

```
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
"zenmux",        # ← NEW
"groq",
...
```

### Settings Fields

```python
# ==================== ZenMux Config ====================
zenmux_api_key: str = Field(default="", validation_alias="ZENMUX_API_KEY")
zenmux_proxy: str = Field(default="", validation_alias="ZENMUX_PROXY")
```

### Factory

```python
def _create_zenmux(config: ProviderConfig, _settings: Settings) -> BaseProvider:
    from providers.zenmux import ZenmuxProvider
    return ZenmuxProvider(config)
```

---

## 5. Smoke Configuration

### Default Model

```python
PROVIDER_SMOKE_DEFAULT_MODELS = {
    ...
    "zenmux": "zenmux/x-ai/grok-4.5-free",
}
```

### Credential Check

```python
def has_provider_configuration(self, provider: str) -> bool:
    ...
    if provider == "zenmux":
        return bool(self.settings.zenmux_api_key.strip())
```

### Env Vars

```bash
# ZenMux Config (Anthropic-compatible Messages at zenmux.ai/api/anthropic)
ZENMUX_API_KEY=""
ZENMUX_PROXY=""
FCC_SMOKE_MODEL_ZENMUX=
```

---

## 6. Unit Tests

File: `tests/providers/test_zenmux.py`

Pattern: follows `test_wafer.py` closely.

### Test Cases

| Test | What it verifies |
|---|---|
| `test_default_base_url` | `ZENMUX_DEFAULT_BASE == "https://zenmux.ai/api/anthropic"` |
| `test_init_uses_default_base_url` | Ctor strips trailing slash, sets `_base_url` and `_provider_name` |
| `test_request_headers` | Has `Bearer` auth, correct `anthropic-version`, `Accept`, `Content-Type` |
| `test_build_request_body_native_shape` | Produces standard native Messages body with model, messages, max_tokens, stream |
| `test_lists_models_from_models_endpoint` | Parses OpenAI-compatible `/models` response |
| `test_stream_uses_post_messages_path` | Sends POST `/messages` with correct headers |
| `test_stream_non_200_maps_to_anthropic_error_event` | 500 → error SSE event |

---

## 7. Version Bump

`pyproject.toml`: PATCH bump (backward-compatible new provider).

Example: `1.2.38` → `1.2.39`

---

## 8. Self-Review Checklist

- [x] No placeholder or TBD sections
- [x] Provider ID `zenmux` is consistent across all files
- [x] All integration points documented: catalog, settings, defaults, factory, smoke, tests, .env.example
- [x] Transport choice (`anthropic_messages`) matches available ZenMux endpoint
- [x] Auth mechanism (`Authorization: Bearer`) matches standard pattern
- [x] Extra body policy (`drop`) is safe — can upgrade later
- [x] Unit test coverage for request building, headers, model listing, streaming, error handling
- [x] Smoke config includes default model and credential check
- [x] Catalog order updated in frozen test
- [x] Version bump policy specified
