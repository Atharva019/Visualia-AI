"""
Pipeline — LangGraph state machine with per-scene loop (V2)

Execution order per scene:
  1. scene_planner → component spec
  2. tts_agent     → generates .mp3 (BEFORE code_gen)
  3. code_gen      → generates JSX referencing the .mp3
  4. reviewer      → validates JSX, writes fixed .jsx to disk
  5. retry/next/skip → conditional routing

After ALL scenes:
  6. root_generator → regenerates Root.jsx with static imports
  7. renderer       → node_modules/.bin/remotion render
  8. thumbnail      → ffmpeg extracts frame at 10% duration
"""

import json
import logging
import os
import uuid
import sys

from langgraph.graph import StateGraph, END

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from orchestrator.state import VideoState
from agents.script_agent import run_script_agent
from agents.scene_planner import run_scene_planner
from agents.code_gen_agent import run_code_gen
from agents.reviewer_agent import run_reviewer
from agents.tts_agent import run_tts_agent
from renderer.root_generator import generate_root_jsx
from renderer.remotion_renderer import render_video
from thumbnail.thumbnail_gen import generate_thumbnail
from config import MAX_RETRY_ATTEMPTS, OUTPUT_DIR, OLLAMA_WARMUP, TEST_MODE, MIN_SCENES, MIN_SCENE_DURATION, MAX_SCENE_DURATION
from llm.router import warmup_local_model

logger = logging.getLogger(__name__)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S"
)


# --- Node functions ---

def advance_scene_index(state: dict) -> dict:
    """Increment current_scene_index to move to next scene."""
    state["current_scene_index"] = state["current_scene_index"] + 1
    logger.info(f"[pipeline] ➡️ Advanced to scene index {state['current_scene_index']}")
    return state


def skip_failed_scene(state: dict) -> dict:
    """Mark current scene as failed and advance to next scene."""
    idx = state["current_scene_index"]
    scene = state["scenes"][idx]
    scene_id = scene["scene_id"]

    scene["status"] = "failed"
    state["scenes"][idx] = scene

    if scene_id not in state.get("failed_scenes", []):
        state["failed_scenes"] = state.get("failed_scenes", []) + [scene_id]

    logger.error(f"[pipeline] ❌ Scene {scene_id} failed after {MAX_RETRY_ATTEMPTS} retries, skipping")
    state["current_scene_index"] = state["current_scene_index"] + 1
    return state


def run_root_generator(state: dict) -> dict:
    """Regenerate Root.jsx from all done scenes before render."""
    logger.info(f"[pipeline] ===== Generating Root.jsx =====")
    scenes = state["scenes"]
    generate_root_jsx(scenes)

    # Save script.json
    output_dir = state["output_dir"]
    script = state.get("script")
    if script:
        script_path = os.path.join(output_dir, "script.json")
        with open(script_path, "w") as f:
            json.dump(script, f, indent=2)
        logger.info(f"[pipeline] Saved script.json to {script_path}")

    return state


def run_renderer_node(state: dict) -> dict:
    """Render the final video using Remotion."""
    logger.info(f"[pipeline] ===== Starting Remotion Render =====")

    output_dir = state["output_dir"]
    output_path = os.path.join(output_dir, "final_video.mp4")

    try:
        render_video(output_path)
        state["final_video_path"] = output_path
        logger.info(f"[pipeline] ✅ Final video: {output_path}")
    except Exception as e:
        error_msg = f"[pipeline] ❌ Render failed: {e}"
        logger.error(error_msg)
        state["error"] = error_msg

    return state


def run_thumbnail_node(state: dict) -> dict:
    """Generate thumbnail from the rendered video."""
    logger.info(f"[pipeline] ===== Generating Thumbnail =====")

    video_path = state.get("final_video_path")
    output_dir = state["output_dir"]
    thumbnail_path = os.path.join(output_dir, "thumbnail.jpg")

    if not video_path or not os.path.exists(video_path):
        logger.error(f"[pipeline] ❌ No rendered video found at: {video_path}")
        return state

    # Calculate total duration from done scenes
    total_duration = sum(
        s["duration_seconds"] for s in state["scenes"] if s["status"] == "done"
    )

    try:
        generate_thumbnail(video_path, thumbnail_path, total_duration)
        state["thumbnail_path"] = thumbnail_path
        state["status"] = "done"
        logger.info(f"[pipeline] ✅ Thumbnail: {thumbnail_path}")
    except Exception as e:
        logger.error(f"[pipeline] ❌ Thumbnail error: {e}")
        state["status"] = "done"  # Video is still done even if thumbnail fails

    return state


# --- Conditional edge ---

def should_retry_or_continue(state: dict) -> str:
    """
    Conditional edge after reviewer. Decides:
    - "retry_code_gen": errors found, retries remaining
    - "next_scene": scene done, more scenes left
    - "skip_scene": max retries exceeded
    - "generate_root": scene done, was last scene
    """
    idx = state["current_scene_index"]
    scenes = state["scenes"]

    if idx >= len(scenes):
        return "generate_root"

    scene = scenes[idx]

    if scene["status"] == "done":
        if idx + 1 < len(scenes):
            return "next_scene"
        else:
            return "generate_root"

    if scene.get("retry_count", 0) >= MAX_RETRY_ATTEMPTS:
        return "skip_scene"

    return "retry_code_gen"


def should_continue_or_finish(state: dict) -> str:
    """After next_scene/skip_scene: check if more scenes remain."""
    idx = state["current_scene_index"]
    if idx >= len(state["scenes"]):
        return "generate_root"
    return "scene_planner"


# --- Build graph ---

def build_pipeline() -> StateGraph:
    """Build the V2 LangGraph pipeline with per-scene loop."""

    graph = StateGraph(VideoState)

    # Add nodes
    graph.add_node("script_agent",   run_script_agent)
    graph.add_node("scene_planner",  run_scene_planner)
    graph.add_node("tts_agent",      run_tts_agent)       # runs BEFORE code_gen
    graph.add_node("code_gen",       run_code_gen)
    graph.add_node("reviewer",       run_reviewer)
    graph.add_node("next_scene",     advance_scene_index)  # increments index
    graph.add_node("skip_scene",     skip_failed_scene)    # marks failed, advances
    graph.add_node("generate_root",  run_root_generator)   # regenerates Root.jsx
    graph.add_node("renderer",       run_renderer_node)
    graph.add_node("thumbnail",      run_thumbnail_node)

    # Set entry point
    graph.set_entry_point("script_agent")

    # Linear edges
    graph.add_edge("script_agent",  "scene_planner")
    graph.add_edge("scene_planner", "tts_agent")       # TTS before code_gen!
    graph.add_edge("tts_agent",     "code_gen")
    graph.add_edge("code_gen",      "reviewer")

    # Conditional after reviewer
    graph.add_conditional_edges(
        "reviewer",
        should_retry_or_continue,
        {
            "retry_code_gen": "code_gen",
            "next_scene":     "next_scene",
            "skip_scene":     "skip_scene",
            "generate_root":  "generate_root"
        }
    )

    # After next/skip: check if more scenes or finish
    graph.add_conditional_edges(
        "next_scene",
        should_continue_or_finish,
        {
            "scene_planner":  "scene_planner",
            "generate_root":  "generate_root"
        }
    )

    graph.add_conditional_edges(
        "skip_scene",
        should_continue_or_finish,
        {
            "scene_planner":  "scene_planner",
            "generate_root":  "generate_root"
        }
    )

    # Post-processing
    graph.add_edge("generate_root", "renderer")
    graph.add_edge("renderer",      "thumbnail")
    graph.set_finish_point("thumbnail")

    return graph.compile()


# --- Entry point ---

def run_pipeline(topic: str, job_id: str = None, jobs: dict = None) -> dict:
    """
    Execute the full video generation pipeline for a topic.

    Args:
        topic: Educational topic to generate a video about
        job_id: Optional job ID (auto-generated if None)
        jobs: Optional jobs dict for progress tracking

    Returns:
        Final pipeline state dict with all results
    """
    if job_id is None:
        job_id = str(uuid.uuid4())

    output_dir = os.path.join(OUTPUT_DIR, job_id)
    os.makedirs(output_dir, exist_ok=True)

    logger.info("=" * 70)
    logger.info(f"[pipeline] 🚀 Starting pipeline for: {topic}")
    logger.info(f"[pipeline] Job ID: {job_id}")
    logger.info(f"[pipeline] Output directory: {output_dir}")
    logger.info("=" * 70)

    # Initial state
    initial_state: VideoState = {
        "job_id":              job_id,
        "topic":               topic,
        "output_dir":          output_dir,
        "script":              None,
        "scenes":              [],
        "current_scene_index": 0,
        "failed_scenes":       [],
        "scene_plans":         {},
        "_current_jsx_code":   {},
        "final_video_path":    None,
        "thumbnail_path":      None,
        "status":              "running",
        "error":               None,
    }

    # Warm up local model before pipeline starts (prevents cold-start timeout on scene_01)
    if OLLAMA_WARMUP:
        warmup_local_model()

    logger.info(f"[pipeline] Mode: {'TEST (4 scenes)' if TEST_MODE else 'PRODUCTION (8+ scenes)'}")
    logger.info(f"[pipeline] Min scenes: {MIN_SCENES}, duration: {MIN_SCENE_DURATION}-{MAX_SCENE_DURATION}s per scene")

    # Build and run
    pipeline = build_pipeline()
    final_state = pipeline.invoke(initial_state)

    # Summary
    failed = final_state.get("failed_scenes", [])
    done = [s for s in final_state.get("scenes", []) if s.get("status") == "done"]

    logger.info("=" * 70)
    logger.info(f"[pipeline] 🏁 Pipeline complete for: {topic}")
    logger.info(f"[pipeline] Output: {output_dir}")
    logger.info(f"[pipeline] Done scenes: {len(done)}, Failed: {len(failed)}")
    if failed:
        logger.warning(f"[pipeline] ⚠️ Failed scenes: {failed}")
    if final_state.get("final_video_path"):
        logger.info(f"[pipeline] 🎬 Video: {final_state['final_video_path']}")
    if final_state.get("thumbnail_path"):
        logger.info(f"[pipeline] 🖼️  Thumbnail: {final_state['thumbnail_path']}")
    logger.info("=" * 70)

    return final_state


# CLI entry point
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Visualia Remotion Pipeline V2")
    parser.add_argument("topic", help="Educational topic to generate a video about")
    args = parser.parse_args()

    run_pipeline(args.topic)