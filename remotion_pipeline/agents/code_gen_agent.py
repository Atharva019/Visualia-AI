"""
Code Gen Agent — Generates template props JSON for current scene (local model)

ARCHITECTURE CHANGE: Instead of generating full JSX (500+ tokens, causes timeout),
the local model now only generates a small props JSON (~50 tokens) that gets
injected into a pre-built Remotion template component.

Flow:
  scene_plan → LLM picks template + generates props JSON → template renders it

Templates available:
  - TitleScene    → title card, intro/outro
  - BulletScene   → key points, summaries
  - MathScene     → formulas, equations, proofs
  - CodeScene     → code examples, algorithms
  - SplitScene    → concept + diagram side by side

The LLM only needs to output ~50 tokens of JSON — fast and reliable on 9B local model.
"""

import logging
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from llm.router import call_llm, strip_json_fences
from config import REMOTION_PROJECT_DIR

logger = logging.getLogger(__name__)

# Maps template name → file in remotion_project/src/templates/
TEMPLATE_MAP = {
    "TitleScene":   "TitleScene",
    "BulletScene":  "BulletScene",
    "MathScene":    "MathScene",
    "CodeScene":    "CodeScene",
    "SplitScene":   "SplitScene",
}

SYSTEM_PROMPT = """You are a JSON data generator for educational video scenes.
Given a scene description, pick the best template and output its props as JSON.

Available templates and their required props:

TitleScene:
{"template":"TitleScene","props":{"title":"string","subtitle":"string"}}

BulletScene:
{"template":"BulletScene","props":{"heading":"string","bullets":["point 1","point 2"]}}

MathScene:
{"template":"MathScene","props":{"heading":"string","formulaHtml":"KaTeX HTML string","explanation":"string","steps":["step 1"]}}

CodeScene:
{"template":"CodeScene","props":{"heading":"string","language":"python","code":"code here\\nline 2","explanation":"string","highlightLines":[1,2]}}

SplitScene:
{"template":"SplitScene","props":{"heading":"string","body":"string","points":["point"],"svgContent":"<circle cx='200' cy='200' r='100' fill='#1565C0' opacity='0.2'/>","svgViewBox":"0 0 400 400"}}

Rules:
- Output ONLY raw JSON, no markdown, no explanation
- Pick the single best template for the scene
- Keep all string values concise and accurate to the scene content
- For MathScene formulaHtml: write plain text math if you don't know KaTeX syntax
- For CodeScene code: use \\n for line breaks inside the JSON string
- For SplitScene svgContent: write simple SVG shapes only (circle, rect, line, text)"""


def _build_scene_jsx(template_name: str, component_name: str,
                     props: dict, scene_id: str, duration_frames: int) -> str:
    """
    Wrap a template with scene-specific props into a final JSX component.
    This runs in Python — no LLM needed for this step.
    """
    props_with_audio = {**props, "audioFile": f"{scene_id}.mp3"}
    props_json = json.dumps(props_with_audio, ensure_ascii=False, indent=2)

    return f"""import {template_name} from "../templates/{template_name}";

const sceneProps = {props_json};

const {component_name} = ({{ audioFile }}) => (
  <{template_name} {{...sceneProps}} audioFile={{audioFile}} />
);

export default {component_name};
"""


def run_code_gen(state: dict) -> dict:
    """
    Generate template props for the current scene using local model.

    Local model only generates ~50 tokens of JSON props — fast and reliable.
    Python then wraps props into final JSX — no LLM needed for that step.
    """
    idx    = state["current_scene_index"]
    scenes = state["scenes"]

    if idx >= len(scenes):
        logger.warning(f"[code_gen_agent] Index {idx} out of range, skipping")
        return state

    scene    = scenes[idx]
    scene_id = scene["scene_id"]

    if scene.get("status") == "failed":
        logger.warning(f"[code_gen_agent] ⚠️  Scene {scene_id} already failed, skipping")
        return state

    scene_plan = state.get("scene_plans", {}).get(scene_id)
    if not scene_plan:
        logger.error(f"[code_gen_agent] ❌ No plan for {scene_id} — marking failed")
        scene["status"]      = "failed"
        scene["retry_count"] = 99
        state["scenes"][idx] = scene
        return state

    component_name  = scene_plan.get("component_name", f"Scene{idx+1:02d}")
    duration_frames = scene_plan.get("duration_frames", 900)
    retry_num       = scene.get("retry_count", 0)

    logger.info(f"[code_gen_agent] ===== Generating props JSON for {scene_id} "
                f"(attempt {retry_num + 1}) =====")

    # Safely stringify animations and elements — scene_planner may return dicts or strings
    def _to_str_list(items: list, limit: int) -> str:
        result = []
        for item in items[:limit]:
            if isinstance(item, dict):
                result.append(item.get("description", item.get("name", str(item))))
            else:
                result.append(str(item))
        return ", ".join(result)

    # Compact user prompt — local model only needs scene context
    user_prompt = (
        f"Scene title: {scene.get('title', '')}\n"
        f"Narration: {scene.get('narration', '')}\n"
        f"Visual hint: {scene_plan.get('visual_hint', scene.get('visual_hint', ''))}\n"
        f"Animations: {_to_str_list(scene_plan.get('animations', []), 3)}\n"
        f"Elements: {_to_str_list(scene_plan.get('elements', []), 4)}\n\n"
        f"Pick the best template and output its props as JSON."
    )

    try:
        raw_output = call_llm("code_gen_agent", SYSTEM_PROMPT, user_prompt)
        raw_output = strip_json_fences(raw_output)
        result     = json.loads(raw_output)

        template_name = result.get("template", "BulletScene")
        props         = result.get("props", {})

        # Validate template exists
        if template_name not in TEMPLATE_MAP:
            logger.warning(f"[code_gen_agent] Unknown template '{template_name}', "
                           f"defaulting to BulletScene")
            template_name = "BulletScene"

        logger.info(f"[code_gen_agent] ✅ Template: {template_name} for {scene_id}")

        # Python builds the final JSX — no LLM needed
        jsx_code = _build_scene_jsx(
            template_name, component_name, props, scene_id, duration_frames
        )

        if "_current_jsx_code" not in state:
            state["_current_jsx_code"] = {}
        state["_current_jsx_code"][scene_id] = jsx_code

        logger.info(f"[code_gen_agent] ✅ Built {len(jsx_code)} chars of JSX for {scene_id}")

    except json.JSONDecodeError as e:
        logger.error(f"[code_gen_agent] ❌ JSON parse error for {scene_id}: {e}")
        logger.error(f"[code_gen_agent] Raw output was: {raw_output[:200]}")
        if "_current_jsx_code" not in state:
            state["_current_jsx_code"] = {}
        state["_current_jsx_code"][scene_id] = ""

    except Exception as e:
        logger.error(f"[code_gen_agent] ❌ Error for {scene_id}: {e}")
        if "_current_jsx_code" not in state:
            state["_current_jsx_code"] = {}
        state["_current_jsx_code"][scene_id] = ""

    state["scenes"][idx] = scene
    return state