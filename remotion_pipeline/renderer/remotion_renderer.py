"""
Remotion Renderer — Calls node_modules/.bin/remotion directly (V2 Fixed)

FIX 1: Corrected CLI argument order for Remotion v4:
        remotion render <entry-file> <composition-id> <output-path>
        The entry file (src/index.jsx) must come before the composition ID.
FIX 2: Added 10-minute timeout (600s) to prevent render hanging indefinitely
FIX 3: stdout logged alongside stderr for better diagnostics on failure
"""

import logging
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import REMOTION_PROJECT_DIR, REMOTION_BIN, WIDTH, HEIGHT, FPS

logger = logging.getLogger(__name__)


def render_video(output_path: str) -> str:
    """
    Render the VisualiaVideo composition to an MP4 file.

    Args:
        output_path: Absolute path for the output MP4

    Returns:
        Absolute path to the rendered video

    Raises:
        FileNotFoundError: If Remotion binary not found (npm install not run)
        RuntimeError: If the render subprocess fails
    """
    if not os.path.exists(REMOTION_BIN):
        raise FileNotFoundError(
            f"Remotion binary not found at:\n  {REMOTION_BIN}\n"
            f"Fix: cd {REMOTION_PROJECT_DIR} && npm install"
        )

    # Remotion v4 CLI: render <entry> <composition-id> <output>
    cmd = [
        REMOTION_BIN, "render",
        "src/index.jsx",       # entry file (root_generator writes here)
        "VisualiaVideo",       # composition ID (set in root_generator)
        output_path,
        "--width",  str(WIDTH),
        "--height", str(HEIGHT),
        "--fps",    str(FPS),
        "--log",    "verbose",
    ]

    logger.info(f"[renderer] Starting render → {output_path}")
    logger.info(f"[renderer] Binary: {REMOTION_BIN}")

    result = subprocess.run(
        cmd,
        cwd=REMOTION_PROJECT_DIR,
        capture_output=True,
        text=True,
        timeout=600  # 10 minutes — long videos need time
    )

    if result.returncode != 0:
        logger.error(f"[renderer] STDOUT:\n{result.stdout[-2000:]}")
        logger.error(f"[renderer] STDERR:\n{result.stderr[-2000:]}")
        raise RuntimeError(
            f"[renderer] Render failed (exit {result.returncode}):\n{result.stderr[-1000:]}"
        )

    logger.info(f"[renderer] ✅ Render complete → {output_path}")
    return output_path