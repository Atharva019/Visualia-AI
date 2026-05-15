"""
Centralized Configuration for Visualia Remotion Pipeline V2

Includes hybrid model routing, video settings, pipeline params, and paths.
ARCHITECTURE: Template-based code generation
- script_agent, scene_planner, reviewer_agent → Groq cloud (reasoning)
- code_gen_agent → LOCAL qwen2.5:9b (only generates ~50 token props JSON now)
 
Why local works now:
  Old approach: LLM generates 400-500 token full JSX → timeout on 9B model
  New approach: LLM generates ~50 token props JSON → fast on any local model
  Python builds the final JSX from pre-built templates — no LLM needed
"""

import os

# --- Models ---
#GEMINI_MODEL = "gemini-2.0-flash"
GROQ_MODEL = "llama-3.1-8b-instant"
LOCAL_MODEL  = "gemma4:e4b"

# Cloud = reasoning/planning/review | Local = code generation
AGENT_MODEL_MAP = {
    "script_agent":   "cloud",
    "scene_planner":  "cloud",
    "reviewer_agent": "cloud",
    "code_gen_agent": "local",
}

# --- Local model settings ---
# Increased to 180s — cold-start model load can take 60-90s on first call
OLLAMA_TIMEOUT = 180
 
# Warm up the local model before pipeline starts so scene_01 doesn't eat the budget loading it
OLLAMA_WARMUP  = True

# --- Rate limit (Groq cloud) ---
GROQ_MAX_RETRIES    = 5
GROQ_RETRY_BACKOFF  = 2
GROQ_RETRY_MAX_WAIT = 60

# --- Test mode ---
TEST_MODE = True

# --- Video ---
FPS    = 30
WIDTH  = 1920
HEIGHT = 1080
MIN_VIDEO_DURATION_SECONDS = 80  if TEST_MODE else 300
MIN_SCENES                 = 4   if TEST_MODE else 8
MAX_SCENE_DURATION         = 25  if TEST_MODE else 60
MIN_SCENE_DURATION         = 15  if TEST_MODE else 20

# --- Pipeline ---
MAX_RETRY_ATTEMPTS = 3
TTS_VOICE         = "en-US-AriaNeural"
TTS_MAX_RETRIES   = 3
TTS_RETRY_DELAY   = 2  # seconds between TTS retry attempts

# --- Paths (always absolute) ---
OUTPUT_DIR            = os.path.abspath(os.path.join(os.path.dirname(__file__), "output"))
REMOTION_PROJECT_DIR  = os.path.abspath(os.path.join(os.path.dirname(__file__), "remotion_project"))
REMOTION_BIN          = os.path.join(
    REMOTION_PROJECT_DIR, "node_modules", ".bin", "remotion"
)
