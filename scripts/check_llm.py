"""Make one LLM call and print the result or the exact error. Never prints the API key.

  python -m scripts.check_llm
"""
from app import config, llm

key = config.GEMINI_API_KEY if config.LLM_PROVIDER == "gemini" else config.ANTHROPIC_API_KEY
model = config.GEMINI_MODEL if config.LLM_PROVIDER == "gemini" else config.ANTHROPIC_MODEL
print(f"provider={config.LLM_PROVIDER} model={model} key_set={bool(key)} key_length={len(key)}")
try:
    print("reply:", llm.complete("Reply with exactly: OK", "ping", 10))
except llm.LLMUnavailable as e:
    print("ERROR:", e)
