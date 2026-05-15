"""
TTS Agent — Generates Edge-TTS audio per scene with retry

FIX 1: On failure, sets retry_count = MAX_RETRY_ATTEMPTS so the conditional
        edge routes to skip_scene — not back to code_gen in an infinite loop
FIX 2: Early-exit guard for already-failed scenes (e.g. scene_planner failure)
        so we don't waste a TTS call on a scene that can never succeed
FIX 3: Copies mp3 into remotion_project/public/ so Remotion can resolve
        relative audio paths during render
"""

import asyncio
import logging
import os
import shutil
import sys
import time

import edge_tts

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import TTS_VOICE, TTS_MAX_RETRIES, TTS_RETRY_DELAY, REMOTION_PROJECT_DIR, MAX_RETRY_ATTEMPTS

logger = logging.getLogger(__name__)


async def _generate_audio(text: str, output_path: str, voice: str):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_path)


def run_tts(text: str, output_path: str, voice: str = TTS_VOICE) -> str:
    for attempt in range(1, TTS_MAX_RETRIES + 1):
        try:
            logger.info(f"[tts_agent] Attempt {attempt}/{TTS_MAX_RETRIES} → {output_path}")
            asyncio.run(_generate_audio(text, output_path, voice))
            logger.info(f"[tts_agent] ✅ Audio saved → {output_path}")
            return output_path
        except Exception as e:
            logger.warning(f"[tts_agent] Attempt {attempt} failed: {e}")
            if attempt < TTS_MAX_RETRIES:
                time.sleep(TTS_RETRY_DELAY)

    raise RuntimeError(f"[tts_agent] All {TTS_MAX_RETRIES} TTS attempts failed")


def run_tts_agent(state: dict) -> dict:
    """
    Generate TTS audio for the current scene.

    FIX: If scene is already "failed" (from scene_planner), skip immediately
    and set retry_count=MAX so the pipeline routes to skip_scene correctly.
    """
    idx    = state["current_scene_index"]
    scenes = state["scenes"]

    if idx >= len(scenes):
        logger.warning(f"[tts_agent] Index {idx} out of range, skipping")
        return state

    scene    = scenes[idx]
    scene_id = scene["scene_id"]

    # FIX: Early-exit for pre-failed scenes — don't waste a TTS call
    if scene.get("status") == "failed":
        logger.warning(f"[tts_agent] ⚠️  Scene {scene_id} already failed, skipping TTS")
        scene["retry_count"] = MAX_RETRY_ATTEMPTS  # ensure skip routing
        state["scenes"][idx] = scene
        return state

    narration = scene.get("narration", "")
    logger.info(f"[tts_agent] ===== Generating audio for {scene_id} =====")

    if not narration:
        logger.warning(f"[tts_agent] ⚠️  No narration for {scene_id}, skipping")
        return state

    output_dir = state["output_dir"]
    scenes_dir = os.path.join(output_dir, "scenes")
    os.makedirs(scenes_dir, exist_ok=True)

    audio_path = os.path.join(scenes_dir, f"{scene_id}.mp3")

    try:
        run_tts(narration, audio_path)
        scene["audio_path"] = audio_path

        # FIX: Copy mp3 into remotion_project/public/ so Remotion can resolve
        # relative audio paths like "scene_01.mp3" during rendering
        public_dir = os.path.join(REMOTION_PROJECT_DIR, "public")
        os.makedirs(public_dir, exist_ok=True)
        public_audio_path = os.path.join(public_dir, f"{scene_id}.mp3")
        shutil.copy2(audio_path, public_audio_path)
        logger.info(f"[tts_agent] ✅ Copied audio to public/ → {public_audio_path}")

    except RuntimeError as e:
        logger.error(f"[tts_agent] ❌ {scene_id}: {e}")
        # FIX: Set retry_count=MAX so conditional edge routes to skip_scene
        scene["status"]      = "failed"
        scene["retry_count"] = MAX_RETRY_ATTEMPTS
        state["failed_scenes"] = state.get("failed_scenes", []) + [scene_id]

    state["scenes"][idx] = scene
    return state