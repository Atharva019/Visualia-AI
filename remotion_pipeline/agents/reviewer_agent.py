"""
Reviewer Agent — Reviews JSX, writes fixed file directly to disk

FIX 1: retry_count now incremented HERE (not in code_gen) — single source of truth
        This gives the full MAX_RETRY_ATTEMPTS budget per scene
FIX 2: JSONDecodeError fallback no longer sets status="done" with broken JSX —
        it now increments retry_count and lets the retry loop handle it
FIX 3: Empty jsx_code (from code_gen timeout/failure) is treated as a retryable
        failure, not silently skipped
"""

import json
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from llm.router import call_llm
from config import MAX_RETRY_ATTEMPTS, REMOTION_PROJECT_DIR

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a senior Remotion JSX code reviewer.
Given a JSX component string, identify all errors and return a corrected version.
Output ONLY raw valid JSON. No markdown fences, no explanation, no preamble.
{
  "valid": boolean,
  "errors": ["list of specific errors found — empty array if none"],
  "fixed_code": "complete corrected JSX as a single JSON-escaped string"
}
Check strictly for:
- Missing or disallowed imports (only react and remotion are allowed)
- Undefined variables or props
- Invalid interpolate() usage (input range must be ascending numeric array)
- Invalid spring() config
- Syntax errors or unclosed JSX tags
- Any reference to external files, images, or require() except staticFile
- Missing default export
- Fade out NOT confined to last 15 frames
- Missing audioFile prop or <Audio /> usage
If the component is valid, set valid: true and copy original code unchanged into fixed_code.
Output raw JSON only — no ```json fences, no extra text whatsoever."""


def run_reviewer(state: dict) -> dict:
    """
    Review JSX for the current scene and write fixed code to disk.

    retry_count is incremented HERE only (not in code_gen_agent).
    This gives the full MAX_RETRY_ATTEMPTS budget per scene.
    """
    idx    = state["current_scene_index"]
    scenes = state["scenes"]

    if idx >= len(scenes):
        logger.warning(f"[reviewer_agent] Index {idx} out of range, skipping")
        return state

    scene    = scenes[idx]
    scene_id = scene["scene_id"]

    # Early-exit for pre-failed scenes
    if scene.get("status") == "failed":
        logger.warning(f"[reviewer_agent] ⚠️  Scene {scene_id} already failed, skipping")
        return state

    jsx_code = state.get("_current_jsx_code", {}).get(scene_id, "")

    logger.info(f"[reviewer_agent] ===== Reviewing {scene_id} ({len(jsx_code)} chars) =====")

    # FIX: Empty code from code_gen timeout/failure → retryable, not silent skip
    if not jsx_code or len(jsx_code) < 50:
        logger.warning(f"[reviewer_agent] ⚠️  Empty or too-short JSX for {scene_id} — retrying")
        scene["retry_count"] = scene.get("retry_count", 0) + 1
        state["scenes"][idx] = scene
        return state

    user_prompt = f"Review this Remotion JSX component and fix any errors:\n\n{jsx_code}"

    try:
        raw_output = call_llm("reviewer_agent", SYSTEM_PROMPT, user_prompt)
        result     = json.loads(raw_output)

        assert "valid"      in result, "Missing 'valid' field in reviewer response"
        assert "fixed_code" in result, "Missing 'fixed_code' field in reviewer response"

        errors_found = result.get("errors", [])

        # Decide which code to write to disk:
        # - If review passes (valid=true), use the ORIGINAL code_gen JSX — it's
        #   Python-generated and guaranteed well-formed.  The reviewer's fixed_code
        #   is often JSON-escaped garbage from the LLM.
        # - If review found errors (valid=false), try the reviewer's fixed_code,
        #   but fall back to original if it looks wrong.
        if result["valid"]:
            final_code = jsx_code  # use original from code_gen
            logger.info(f"[reviewer_agent] ✅ {scene_id} passed review — using original JSX")
        else:
            fixed_code = result["fixed_code"]
            # Sanity check: fixed_code must look like actual JSX, not JSON
            if fixed_code and len(fixed_code) >= 50 and "import" in fixed_code:
                final_code = fixed_code
            else:
                final_code = jsx_code  # fallback to original
            logger.warning(f"[reviewer_agent] ⚠️  {scene_id} has {len(errors_found)} errors: "
                           f"{errors_found}")

        if not final_code or len(final_code) < 50:
            raise ValueError("final_code is empty or too short")

        # Write final code directly to .jsx file
        compositions_dir = os.path.join(REMOTION_PROJECT_DIR, "src", "compositions")
        os.makedirs(compositions_dir, exist_ok=True)
        jsx_path = os.path.join(compositions_dir, f"{scene_id}.jsx")
        with open(jsx_path, "w") as f:
            f.write(final_code)
        logger.info(f"[reviewer_agent] 📝 Wrote JSX → {jsx_path}")

        # Archive copy in output dir
        output_scenes_dir = os.path.join(state["output_dir"], "scenes")
        os.makedirs(output_scenes_dir, exist_ok=True)
        with open(os.path.join(output_scenes_dir, f"{scene_id}.jsx"), "w") as f:
            f.write(final_code)

        if result["valid"]:
            scene["jsx_path"] = jsx_path
            scene["status"]   = "done"
        else:
            # FIX: Increment retry_count here — single source of truth
            scene["retry_count"] = scene.get("retry_count", 0) + 1
            if scene["retry_count"] >= MAX_RETRY_ATTEMPTS:
                logger.error(f"[reviewer_agent] ❌ {scene_id} exhausted retries")
                scene["status"] = "failed"

    except json.JSONDecodeError as e:
        # FIX: Do NOT set status="done" with unreviewed broken JSX
        # Treat as retryable failure instead
        logger.error(f"[reviewer_agent] ❌ JSON parse error for {scene_id}: {e}")
        scene["retry_count"] = scene.get("retry_count", 0) + 1
        if scene["retry_count"] >= MAX_RETRY_ATTEMPTS:
            logger.error(f"[reviewer_agent] ❌ {scene_id} exhausted retries after JSON errors")
            scene["status"] = "failed"

    except Exception as e:
        logger.error(f"[reviewer_agent] ❌ Error reviewing {scene_id}: {e}")
        scene["retry_count"] = scene.get("retry_count", 0) + 1
        if scene["retry_count"] >= MAX_RETRY_ATTEMPTS:
            scene["status"] = "failed"

    state["scenes"][idx] = scene
    return state