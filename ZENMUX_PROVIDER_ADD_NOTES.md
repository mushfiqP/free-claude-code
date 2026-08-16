# ZenMux Provider + Admin Add Note

## Goal

Enable a generic admin-panel flow for adding a new provider with a plus icon. The admin flow should let the user pick:

- provider compatibility type: `openai` or `anthropic`
- provider name / display name
- base API URL
- API key or secret
- optional proxy URL
- optional provider-specific settings (version header, region, etc.)

This note is written to support ZenMux as a concrete example and to help implement a reusable provider-add path in the admin UI.

## Current ZenMux state

The repository currently contains a legacy ZenMux implementation under:

- `providers/zenmux/__init__.py`
- `providers/zenmux/client.py`
- `tests/providers/test_zenmux.py`
- `tests/providers/test_zenmux_live.py`
- `tests/providers/test_zenmux_model.sh`

ZenMux is an Anthropic-compatible Messages gateway with:

- `ZENMUX_DEFAULT_BASE = "https://zenmux.ai/api/anthropic/v1"`
- an auth header of `x-api-key`
- `anthropic-version` in request headers
- OpenAI-compatible model list endpoint shape at `/models`

## Admin Add flow

### 1. Plus icon entry point

- Add a plus button in the admin provider list UI.
- When clicked, open a modal or form screen for provider creation.

### 2. Provider type selection

- Two compatibility options:
  - `OpenAI-compatible`
  - `Anthropic-compatible`

### 3. Provider metadata fields

Required fields:

- `Provider name` (display name)
- `Provider ID` or slug
- `Provider compatibility type`
- `Base API URL`
- `API key / secret`
- `Proxy URL` (optional)

Optional fields:

- `Version header` or `API version`
- `Region` or `deployment ID`
- `Additional headers`

### 4. Metadata model

Define a provider metadata schema such as:

```python
class ProviderMetadata(BaseModel):
    provider_id: str
    display_name: str
    compatibility: Literal["openai", "anthropic"]
    base_url: HttpUrl
    credential_env: str
    credential_attr: str
    proxy_attr: str | None = None
    extra_headers: dict[str, str] | None = None
```

### 5. Persisting the config

- Save provider metadata to a centralized registry file or database.
- For the current codebase, store the provider descriptor in `src/free_claude_code/config/provider_catalog.py`.
- Store secrets via env names or secure config if possible.

## ZenMux example mapping

For ZenMux, the base provider metadata should be:

- provider_id: `zenmux`
- display_name: `ZenMux`
- compatibility: `anthropic`
- base_url: `https://zenmux.ai/api/anthropic/v1`
- credential_env: `ZENMUX_API_KEY`
- credential_attr: `zenmux_api_key`
- proxy_attr: `zenmux_proxy`
- extra_headers: `{"anthropic-version": "2024-12-01"}` or similar when needed

## Implementation guidance

### Runtime/catalog integration

1. Add ZenMux descriptor to `src/free_claude_code/config/provider_catalog.py` if the new source tree is active.
2. Add `zenmux_api_key` and `zenmux_proxy` fields to `src/free_claude_code/config/settings.py`.
3. Add a provider factory entry in `src/free_claude_code/providers/runtime/factory.py` to construct a ZenMux adapter.

### Generic provider builder

- Use a generic factory that can accept provider metadata and create either an OpenAI-compatible or Anthropic-compatible transport.
- For Anthropic-compatible providers, map to the shared Anthropic transport primitives.
- For OpenAI-compatible providers, map to the shared OpenAI chat transport primitives.

### Request construction

For Anthropic-compatible providers like ZenMux:

- requests should use the Messages/Anthropic request body shape
- auth should use the provider-specific header (`x-api-key`) and any additional headers
- model listing should work with the provider’s `/models` endpoint

For OpenAI-compatible providers:

- use the shared OpenAI provider request shape
- support standard OpenAI headers and base URLs

### Admin panel UX

- The add-provider form should show only fields relevant to the selected compatibility type.
- For `anthropic` type, show:
  - `API URL`
  - `API key`
  - `Version header` or `Anthropic version`
  - `Proxy URL`

- For `openai` type, show:
  - `API URL`
  - `API key`
  - `Organization ID` / `deployment`
  - `Proxy URL`

## Testing

- Add tests for generic provider metadata parsing.
- Add tests for the admin add flow and descriptor creation.
- Add provider-specific integration tests for ZenMux:
  - verify `x-api-key` auth header
  - verify base URL normalization
  - verify `/models` model listing behavior
  - verify stream response handling

## Notes for branch reset behavior

- `origin/main` should be the source of truth for all non-ZenMux code.
- Any provider-add or ZenMux changes must be rewritten on top of `origin/main`, not preserved from the local `mash` branch.
- Keep the existing `mash` branch changes only for the actual ZenMux provider lines and files.

## Recommendation

To support the plus-icon admin add UI, implement provider metadata registration first, then wire the UI to that metadata rather than hardcoding provider constructors.

That will make ZenMux one example of a provider that can be added dynamically, while allowing the admin panel to add any future OpenAI- or Anthropic-compatible gateway by URL and API key.
