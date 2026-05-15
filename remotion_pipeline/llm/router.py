"""
Hybrid LLM Router — Unified interface for cloud (Groq) and local (Ollama) models.

CHANGE 1: OLLAMA_TIMEOUT now read from config (180s) instead of hardcoded 120s
CHANGE 2: Added warmup_local_model() — call this before pipeline starts to
          pre-load qwen2.5:9b into RAM so scene_01 doesn't timeout on cold start
CHANGE 3: Groq RateLimitError retry with exponential backoff + retry-after parsing
"""

import os
import re
import time
import logging
import threading
import sys

import ollama
from groq import Groq, RateLimitError
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    AGENT_MODEL_MAP,
    GROQ_MODEL,
    LOCAL_MODEL,
    GROQ_MAX_RETRIES,
    GROQ_RETRY_BACKOFF,
    GROQ_RETRY_MAX_WAIT,
    OLLAMA_TIMEOUT,
    OLLAMA_WARMUP,
)

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
logger      = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Fence strippers
# ---------------------------------------------------------------------------

def strip_json_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r'^```json\s*', '', text)
    text = re.sub(r'^```\s*',     '', text)
    text = re.sub(r'\s*```$',     '', text)
    return text.strip()


def strip_jsx_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r'^```(?:jsx|javascript|js|tsx)\s*', '', text)
    text = re.sub(r'^```\s*', '', text)
    text = re.sub(r'\s*```$', '', text)
    return text.strip()


# ---------------------------------------------------------------------------
# Local model warmup — call ONCE before pipeline starts
# ---------------------------------------------------------------------------

def warmup_local_model() -> bool:
    """
    Send a trivial request to the local model to force it to load into RAM.
    Without this, the first real request (scene_01) spends 60-90s loading
    the model, burning through the timeout budget before generating anything.

    Returns True if warmup succeeded, False if model unavailable.
    """
    if not OLLAMA_WARMUP:
        return True

    logger.info(f"[LLMRouter] 🔥 Warming up local model ({LOCAL_MODEL})...")
    start = time.time()

    result    = [None]
    error_box = [None]

    def _ping():
        try:
            response = ollama.chat(
                model=LOCAL_MODEL,
                messages=[{"role": "user", "content": "Hi"}]
            )
            result[0] = response["message"]["content"]
        except Exception as e:
            error_box[0] = e

    thread = threading.Thread(target=_ping, daemon=True)
    thread.start()
    thread.join(timeout=OLLAMA_TIMEOUT)

    elapsed = time.time() - start

    if thread.is_alive():
        logger.error(f"[LLMRouter] ❌ Warmup timed out after {elapsed:.0f}s — "
                     f"model may not be running. Check: ollama serve")
        return False

    if error_box[0]:
        logger.error(f"[LLMRouter] ❌ Warmup failed: {error_box[0]}")
        return False

    logger.info(f"[LLMRouter] ✅ Model warm in {elapsed:.1f}s — ready")
    return True


# ---------------------------------------------------------------------------
# Groq call with rate limit retry
# ---------------------------------------------------------------------------

def _parse_retry_after(error_message: str):
    """Parse Groq's 'Please try again in Xs' from error message."""
    match = re.search(r'try again in ([\d.]+)s', error_message, re.IGNORECASE)
    if match:
        return float(match.group(1)) + 1
    match = re.search(r'try again in (\d+)m([\d.]+)s', error_message, re.IGNORECASE)
    if match:
        return int(match.group(1)) * 60 + float(match.group(2)) + 1
    return None


def _call_groq_with_retry(model: str, messages: list, temperature: float = 0.7) -> str:
    for attempt in range(1, GROQ_MAX_RETRIES + 1):
        try:
            response = groq_client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                timeout=60,
            )
            return response.choices[0].message.content

        except RateLimitError as e:
            if attempt == GROQ_MAX_RETRIES:
                raise RuntimeError(
                    f"[LLMRouter] Groq rate limit — gave up after {GROQ_MAX_RETRIES} retries"
                ) from e

            wait = _parse_retry_after(str(e))
            if wait is None:
                wait = min(GROQ_RETRY_BACKOFF * (2 ** (attempt - 1)), GROQ_RETRY_MAX_WAIT)

            logger.warning(f"[LLMRouter] ⚠️  Rate limit (attempt {attempt}/{GROQ_MAX_RETRIES}) "
                           f"— waiting {wait:.0f}s...")
            time.sleep(wait)

        except Exception as e:
            raise RuntimeError(f"[LLMRouter] Groq call failed: {e}") from e

    raise RuntimeError("[LLMRouter] Groq retry loop exhausted")


# ---------------------------------------------------------------------------
# Main router
# ---------------------------------------------------------------------------

def call_llm(agent_name: str, system_prompt: str, user_prompt: str) -> str:
    """
    Unified LLM call. Routes to cloud (Groq) or local (Ollama) based on config.
    """
    backend = AGENT_MODEL_MAP.get(agent_name, "cloud")
    logger.info(f"[LLMRouter] Agent={agent_name}, Backend={backend}")

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user",   "content": user_prompt},
    ]

    # --- Cloud (Groq) ---
    if backend == "cloud":
        result = _call_groq_with_retry(GROQ_MODEL, messages)
        result = strip_json_fences(result)
        logger.info(f"[LLMRouter] ✅ Cloud response: {len(result)} chars")
        return result

    # --- Local (Ollama) ---
    elif backend == "local":
        result_box = [None]
        error_box  = [None]

        def _call():
            try:
                response = ollama.chat(model=LOCAL_MODEL, messages=messages)
                result_box[0] = strip_json_fences(response["message"]["content"])
            except Exception as e:
                error_box[0] = e

        thread = threading.Thread(target=_call, daemon=True)
        thread.start()
        thread.join(timeout=OLLAMA_TIMEOUT)

        if thread.is_alive():
            raise TimeoutError(
                f"[LLMRouter] Local model ({LOCAL_MODEL}) timed out after {OLLAMA_TIMEOUT}s. "
                f"Is ollama running? Run: ollama serve"
            )
        if error_box[0]:
            raise RuntimeError(f"[LLMRouter] Local error: {error_box[0]}") from error_box[0]

        result = result_box[0]
        logger.info(f"[LLMRouter] ✅ Local response: {len(result)} chars")
        return result

    else:
        raise ValueError(f"[LLMRouter] Unknown backend: {backend}")