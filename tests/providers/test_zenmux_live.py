"""
ZenMux provider live test script.

Usage:
    uv run python test_zenmux_live.py <model> "<prompt>"

Example:
    uv run python test_zenmux_live.py "x-ai/grok-4.5-free" "What is 2+2?"
"""

import asyncio
import json
import os
import sys
import time

from api.models.anthropic import Message, MessagesRequest
from core.anthropic.stream_contracts import parse_sse_text
from providers.base import ProviderConfig
from providers.zenmux import ZENMUX_DEFAULT_BASE, ZenmuxProvider


async def run_test(api_key: str, model: str, prompt: str) -> dict:
    """Run a single test against the ZenMux provider and return results."""
    config = ProviderConfig(
        api_key=api_key,
        base_url=ZENMUX_DEFAULT_BASE,
        rate_limit=100,
        rate_window=60,
    )
    provider = ZenmuxProvider(config)

    request = MessagesRequest(
        model=model,
        messages=[Message(role="user", content=prompt)],
        max_tokens=4096,
    )

    start_time = time.monotonic()
    error: str | None = None
    try:
        sse_text_parts = [
            chunk
            async for chunk in provider.stream_response(
                request, request_id="TEST_ZENMUX"
            )
        ]
    except Exception as e:
        error = f"{type(e).__name__}: {e}"
        sse_text_parts = []

    elapsed = time.monotonic() - start_time
    sse_text = "".join(sse_text_parts)
    events = parse_sse_text(sse_text)

    full_text = ""
    for event in events:
        if (
            event.event == "content_block_delta"
            and event.data.get("delta", {}).get("type") == "text_delta"
        ):
            full_text += event.data["delta"].get("text", "")
        elif (
            event.event == "content_block_start"
            and event.data.get("content_block", {}).get("type") == "text"
        ):
            full_text += event.data["content_block"].get("text", "")

    error_events = [e for e in events if e.event == "error"]
    error_messages = []
    for ev in error_events:
        err_data = ev.data
        if isinstance(err_data, dict):
            err_obj = err_data.get("error", err_data)
            if isinstance(err_obj, dict):
                error_messages.append(err_obj.get("message", str(err_obj)))
            else:
                error_messages.append(str(err_obj))
        else:
            error_messages.append(str(err_data))

    return {
        "model": model,
        "prompt": prompt,
        "full_text": full_text,
        "elapsed_seconds": round(elapsed, 2),
        "error": error,
        "error_events": error_messages,
        "event_count": len(events),
        "has_error": error is not None or len(error_events) > 0,
    }


async def main() -> None:
    if len(sys.argv) < 3:
        print('Usage: uv run python test_zenmux_live.py <model> "<prompt>"', flush=True)
        sys.exit(1)

    api_key = os.environ.get("ZENMUX_API_KEY", "")
    if not api_key:
        print("ERROR: ZENMUX_API_KEY environment variable is not set.", flush=True)
        sys.exit(1)

    model = sys.argv[1]
    prompt = sys.argv[2]

    result = await run_test(api_key, model, prompt)
    print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
