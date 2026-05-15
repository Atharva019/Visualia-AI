"""
Root.jsx Generator — Regenerates Root.jsx from scene list before render

Root.jsx must be regenerated fresh after all scene files are written.
Remotion does not support true dynamic imports — all components must be
statically imported.
"""

import os
import logging
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import REMOTION_PROJECT_DIR

logger = logging.getLogger(__name__)


def generate_root_jsx(scenes: list) -> None:
    """
    Generate Root.jsx with static imports for all done scenes.

    Args:
        scenes: List of SceneState dicts
    """
    done_scenes = [s for s in scenes if s["status"] == "done"]

    if not done_scenes:
        logger.warning("[root_generator] No done scenes to compose")
        return

    imports = "\n".join([
        f'import {s["component_name"]} from "./compositions/{s["scene_id"]}";'
        for s in done_scenes
    ])

    sequences = "\n".join([
        f'      <Series.Sequence durationInFrames={{{s["duration_frames"]}}}>\n'
        f'        <{s["component_name"]} audioFile="{s["scene_id"]}.mp3" />\n'
        f'      </Series.Sequence>'
        for s in done_scenes
    ])

    total_frames = sum(s["duration_frames"] for s in done_scenes)

    root_content = f"""import {{ Composition, Series, registerRoot }} from "remotion";
{imports}

const MainVideo = () => (
  <Series>
{sequences}
  </Series>
);

export const RemotionRoot = () => (
  <Composition
    id="VisualiaVideo"
    component={{MainVideo}}
    durationInFrames={{{total_frames}}}
    fps={{30}}
    width={{1920}}
    height={{1080}}
  />
);

registerRoot(RemotionRoot);
"""

    root_path = os.path.join(REMOTION_PROJECT_DIR, "src", "index.jsx")
    os.makedirs(os.path.dirname(root_path), exist_ok=True)

    with open(root_path, "w") as f:
        f.write(root_content)

    logger.info(f"[root_generator] Root.jsx written with {len(done_scenes)} scenes "
                f"({total_frames} total frames)")
