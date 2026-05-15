"""
Scene Planner Agent — Plans each scene individually into component spec JSON

FIX 1: On failure, sets retry_count = MAX_RETRY_ATTEMPTS so conditional edge
        correctly routes to skip_scene instead of looping back to code_gen forever
FIX 2: Added early-exit guard — if scene already failed/done, skip immediately
"""

import json
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from llm.router import call_llm
from config import FPS, MAX_RETRY_ATTEMPTS

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a Remotion scene component planner.
Given a single scene JSON object, produce a detailed component specification.
Output ONLY raw valid JSON. No markdown fences, no explanation, no preamble.
{
  "component_name": "string (PascalCase, e.g. NewtonsFirstLawScene)",
  "duration_frames": number,
  "fps": 30,
  "animations": ["detailed description of each animation step with timing"],
  "elements": ["list of UI elements: text blocks, SVG shapes, KaTeX formulas"],
  "color_palette": {
    "background":        "#f8f9fa",
    "primary_text":      "#1a1a2e",
    "accent":            "#1565C0",
    "secondary_accent":  "#00897B",
    "highlight":         "#FFA726"
  },
  "audio_file": "scene_01.mp3"
}
Rules:
- duration_frames must equal duration_seconds * 30 exactly
- Background must always be white (#ffffff) or very light gray (#f8f9fa)
- Never use dark backgrounds
- Accent colors: deep blue (#1565C0) or teal (#00897B) — 3Blue1Brown inspired
- Typography: clean sans-serif, generous whitespace, large readable text
- All animations must be achievable with Remotion interpolate() and spring()
- Never reference external image files
- Output raw JSON only — no ```json fences, no extra text whatsoever"""


def run_scene_planner(state: dict) -> dict:
    """
    Generate component plan for the current scene (at current_scene_index).
    """
    idx    = state["current_scene_index"]
    scenes = state["scenes"]

    if idx >= len(scenes):
        logger.warning(f"[scene_planner] Index {idx} out of range, skipping")
        return state

    scene    = scenes[idx]
    scene_id = scene["scene_id"]

    # FIX: Early-exit if scene already failed (e.g. from a previous pass)
    if scene.get("status") in ("done", "failed"):
        logger.info(f"[scene_planner] Scene {scene_id} already {scene['status']}, skipping")
        return state

    logger.info(f"[scene_planner] ===== Planning scene {idx+1}/{len(scenes)}: "
                f"{scene_id} — {scene['title']} =====")

    scene_input = {
        "scene_id":         scene["scene_id"],
        "title":            scene["title"],
        "narration":        scene["narration"],
        "duration_seconds": scene["duration_seconds"],
        "visual_hint":      scene["visual_hint"],
    }

    user_prompt = (
        f"Create a Remotion component plan for this scene:\n"
        f"{json.dumps(scene_input, indent=2)}"
    )

    try:
        raw_output = call_llm("scene_planner", SYSTEM_PROMPT, user_prompt)
        plan       = json.loads(raw_output)

        # Enforce calculated values — never trust LLM for these
        duration_seconds         = scene["duration_seconds"]
        plan["duration_frames"]  = duration_seconds * FPS
        plan["fps"]              = FPS
        plan["audio_file"]       = f"{scene_id}.mp3"

        scene["component_name"]  = plan.get("component_name", f"Scene{idx+1:02d}")
        scene["duration_frames"] = plan["duration_frames"]

        if "scene_plans" not in state:
            state["scene_plans"] = {}
        state["scene_plans"][scene_id] = plan

        logger.info(f"[scene_planner] ✅ {scene_id}: "
                    f"component={scene['component_name']}, "
                    f"frames={scene['duration_frames']}")

    except (json.JSONDecodeError, AssertionError, Exception) as e:
        # FIX: Set retry_count = MAX so the conditional edge skips this scene
        # Without this, should_retry_or_continue loops back to code_gen forever
        scene["status"]      = "failed"
        scene["retry_count"] = MAX_RETRY_ATTEMPTS
        state["failed_scenes"] = state.get("failed_scenes", []) + [scene_id]
        logger.error(f"[scene_planner] ❌ Failed to plan {scene_id}: {e}")

    state["scenes"][idx] = scene
    return state