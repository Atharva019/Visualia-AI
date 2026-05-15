"""
Script Agent — Generates narration script + scene breakdown JSON

Uses Gemini (cloud) via the hybrid LLM router.
Produces structured JSON with title, scenes, narrations, durations, and visual hints.
"""

import json
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from llm.router import call_llm
from config import MIN_SCENES, MIN_VIDEO_DURATION_SECONDS, MIN_SCENE_DURATION, MAX_SCENE_DURATION, TEST_MODE

def get_system_prompt() -> str:
    return SYSTEM_PROMPT_TEMPLATE.format(
        min_scenes=MIN_SCENES,
        min_duration=MIN_VIDEO_DURATION_SECONDS,
        min_scene_dur=MIN_SCENE_DURATION,
        max_scene_dur=MAX_SCENE_DURATION,
    )

logger = logging.getLogger(__name__)

SYSTEM_PROMPT_TEMPLATE = """You are an expert educational video scriptwriter specializing in Math, Physics,
and Computer Science.
Given a topic, generate a detailed narration script for a 5+ minute educational video.
Output ONLY raw valid JSON. No markdown fences, no explanation, no preamble.
Use this exact structure:
{{
  "title": "string",
  "total_duration_seconds": number,
  "scenes": [
    {{
      "scene_id": "scene_01",
      "title": "string",
      "narration": "string (3-6 sentences spoken aloud by TTS)",
      "duration_seconds": number,
      "visual_hint": "specific description of what React/Remotion should animate"
    }}
  ]
}}
Rules:
- Minimum {min_scenes} scenes
- total_duration_seconds must be >= {min_duration}
- Sum of all scene duration_seconds must equal total_duration_seconds exactly
- Each scene duration_seconds must be >= {min_scene_dur} and <= {max_scene_dur}
- visual_hint must describe only things achievable with React, inline SVG, and CSS
- Never reference images, video files, or external assets in visual_hint
- Output raw JSON only — no ```json fences, no extra text whatsoever"""


def run_script_agent(state: dict) -> dict:
    """
    Generate a narration script and populate scenes list in state.

    Args:
        state: Pipeline state containing 'topic'

    Returns:
        Updated state with 'script' and initialized 'scenes' list
    """
    topic = state["topic"]
    logger.info(f"[script_agent] ===== STARTING Script Generation =====")
    logger.info(f"[script_agent] Topic: {topic}")

    user_prompt = f"Create a detailed educational video script about: {topic}"

    try:
        raw_output = call_llm("script_agent", get_system_prompt(), user_prompt)
        logger.info(f"[script_agent] Raw output length: {len(raw_output)} chars")

        script = json.loads(raw_output)

        # Validate structure
        assert "title" in script, "Missing 'title' field"
        assert "scenes" in script, "Missing 'scenes' field"
        assert len(script["scenes"]) >= MIN_SCENES, f"Need >= {MIN_SCENES} scenes, got {len(script['scenes'])}"

        total_duration = sum(s.get("duration_seconds", 0) for s in script["scenes"])
        script["total_duration_seconds"] = total_duration

        logger.info(f"[script_agent] ✅ Generated script: '{script['title']}'")
        logger.info(f"[script_agent]    Scenes: {len(script['scenes'])}, "
                     f"Duration: {total_duration}s")

        state["script"] = script

        # Initialize scenes list with SceneState objects
        scenes = []
        for s in script["scenes"]:
            scenes.append({
                "scene_id":         s["scene_id"],
                "title":            s.get("title", ""),
                "narration":        s.get("narration", ""),
                "duration_seconds": s.get("duration_seconds", 30),
                "visual_hint":      s.get("visual_hint", ""),
                "component_name":   None,
                "duration_frames":  None,
                "jsx_path":         None,
                "audio_path":       None,
                "retry_count":      0,
                "status":           "pending",
            })
        state["scenes"] = scenes
        state["current_scene_index"] = 0

    except json.JSONDecodeError as e:
        error_msg = f"[script_agent] ❌ JSON parse error: {e}"
        logger.error(error_msg)
        state["error"] = error_msg
        state["status"] = "failed"
    except AssertionError as e:
        error_msg = f"[script_agent] ❌ Validation error: {e}"
        logger.error(error_msg)
        state["error"] = error_msg
        state["status"] = "failed"
    except Exception as e:
        error_msg = f"[script_agent] ❌ Unexpected error: {e}"
        logger.error(error_msg)
        state["error"] = error_msg
        state["status"] = "failed"

    logger.info(f"[script_agent] ===== FINISHED Script Generation =====")
    return state