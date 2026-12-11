"""Thin LLM client. Provider is chosen by env (gemini | anthropic | none).
With 'none' (or on any provider error) the agent falls back to extractive answers.
Failures are logged and counted so a fallback is never silent."""
import logging
import time

import httpx

from . import config

log = logging.getLogger("ska.llm")
stats = {"calls": 0, "failures": 0, "last_error": ""}


class LLMUnavailable(Exception):
    pass


def available() -> bool:
    if config.LLM_PROVIDER == "gemini":
        return bool(config.GEMINI_API_KEY)
    if config.LLM_PROVIDER == "anthropic":
        return bool(config.ANTHROPIC_API_KEY)
    return False


def _post(url: str, headers: dict, payload: dict) -> dict:
    last = None
    for attempt in range(4):
        try:
            r = httpx.post(url, headers=headers, json=payload, timeout=60)
        except httpx.HTTPError as e:
            last = e
            time.sleep(2 ** attempt)
            continue
        if r.status_code in (429, 500, 502, 503):
            last = RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
            time.sleep(5 * (attempt + 1))
            continue
        if r.status_code >= 400:
            # Provider error body (never contains our key, which is sent as a header).
            raise LLMUnavailable(f"HTTP {r.status_code}: {r.text[:300]}")
        return r.json()
    raise LLMUnavailable(str(last))


def complete(system: str, user: str, max_tokens: int = 600) -> str:
    if not available():
        raise LLMUnavailable("no LLM configured")
    stats["calls"] += 1
    try:
        return _complete(system, user, max_tokens)
    except LLMUnavailable as e:
        stats["failures"] += 1
        stats["last_error"] = str(e)
        log.warning("LLM call failed, falling back: %s", e)
        raise


def _complete(system: str, user: str, max_tokens: int) -> str:
    try:
        if config.LLM_PROVIDER == "gemini":
            gen = {"temperature": 0,
                   # Thinking tokens count against this limit, so never pass a tiny value.
                   "maxOutputTokens": max(max_tokens, 2048)}
            if config.GEMINI_MODEL.startswith("gemini-2.5"):
                gen["thinkingConfig"] = {"thinkingBudget": 0}  # 2.5-only option
            data = _post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{config.GEMINI_MODEL}:generateContent",
                {"x-goog-api-key": config.GEMINI_API_KEY},
                {
                    "systemInstruction": {"parts": [{"text": system}]},
                    "contents": [{"role": "user", "parts": [{"text": user}]}],
                    "generationConfig": gen,
                },
            )
            parts = data["candidates"][0].get("content", {}).get("parts", [])
            text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
            if not text.strip():
                raise LLMUnavailable(f"empty reply (finishReason={data['candidates'][0].get('finishReason')})")
            return text.strip()
        data = _post(
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": config.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01"},
            {"model": config.ANTHROPIC_MODEL, "max_tokens": max_tokens, "temperature": 0,
             "system": system, "messages": [{"role": "user", "content": user}]},
        )
        return data["content"][0]["text"].strip()
    except (KeyError, IndexError, httpx.HTTPError) as e:
        raise LLMUnavailable(str(e))
