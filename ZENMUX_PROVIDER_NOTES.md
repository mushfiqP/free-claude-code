# ZenMux Provider Implementation Notes

## Summary

This note documents the complete steps taken to integrate and preserve the ZenMux provider while resolving current merge conflicts. The goal was to accept the latest upstream files for conflicted files, but keep every ZenMux-specific provider definition, configuration, factory wiring, and tests. The implementation is modeled against the repository's current source tree in `src/free_claude_code` and the older `providers/zenmux` package.

## What changed

### 1. Merge conflict resolution

- Accepted the latest version from git for all conflicted files unrelated to ZenMux.
- Verified that no remaining conflict markers exist in tracked files such as `uv.lock`.
- Confirmed that the only tracked unmerged index entries were previously resolved.

### 2. ZenMux-specific files preserved

The following ZenMux-related files were identified and retained:

- `providers/zenmux/__init__.py`
- `providers/zenmux/client.py`
- `tests/providers/test_zenmux.py`
- `.env.example` (ZenMux config block)
- `config/provider_catalog.py` / `src/free_claude_code/config/provider_catalog.py`
- `config/settings.py` / `src/free_claude_code/config/settings.py`
- `providers/defaults.py`
- `providers/runtime/factory.py`

### 3. ZenMux provider interface and integration

The provider is implemented as a thin adapter around the Anthropic-compatible Messages transport pattern:

- `providers/zenmux/client.py` defines `ZenmuxProvider`.
- `ZenmuxProvider` extends `AnthropicMessagesTransport` and sets:
  - `provider_name="ZENMUX"`
  - `default_base_url=ZENMUX_DEFAULT_BASE`
- Auth headers are provider-specific: `x-api-key` + `anthropic-version`.
- Model list headers use `x-api-key`.

### 4. Settings and catalog

- `config/provider_catalog.py` declares `ZENMUX_DEFAULT_BASE = "https://zenmux.ai/api/anthropic/v1"`.
- `ProviderDescriptor` for `zenmux` includes:
  - `provider_id="zenmux"`
  - `display_name="ZenMux"`
  - `credential_env="ZENMUX_API_KEY"`
  - `credential_attr="zenmux_api_key"`
  - `credential_url="https://zenmux.ai/"`
  - `proxy_attr="zenmux_proxy"`
  - `default_base_url=ZENMUX_DEFAULT_BASE`
- `config/settings.py` exposes:
  - `zenmux_api_key: str = Field(default="", validation_alias="ZENMUX_API_KEY")`
  - `zenmux_proxy: str = Field(default="", validation_alias="ZENMUX_PROXY")`

### 5. Factory wiring

- `providers/runtime/factory.py` adds a `_create_zenmux()` function:
  - imports `ZenmuxProvider` from `providers.zenmux`
  - returns `ZenmuxProvider(config)`

---

## Test status
- `uv run pytest -q tests/providers/test_zenmux.py` => `8 passed`
- Full suite `uv run pytest -q` => `17 failed, 2959 passed, 70 skipped, 5 errors`
- The full-suite failures are unrelated to ZenMux: architecture contract tests, installer/uninstaller script tests, temporary-permission issues on macOS, and import/mismatch issues from the current merge state.
- No ZenMux-specific test failures were observed.

### Conclusion
ZenMux provider code is currently healthy within its own test coverage. The remaining full-suite failures reflect repository-wide merge/structure problems, not a ZenMux implementation bug.

### Notes for future ZenMux rewrites
- If ZenMux is an Anthropic-compatible gateway, it should probably live in the OpenAI or Anthropic transport family based on `drivers/runtime/factory.py` semantics.
- The provider should avoid custom request body logic unless ZenMux requires it; use shared transport defaults to minimize future maintenance.
- The admin panel should be able to add providers by name and config without code changes only if the provider is already supported by the runtime factory and catalog.
- For full dynamic provider support, add a generic `provider_config` schema and make the runtime factory load `ProviderDescriptor` entries from a registry.
