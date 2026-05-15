"""
VideoState — Shared state schema for the V2 LangGraph pipeline

Defines SceneState (per-scene tracking) and VideoState (top-level pipeline state)
with retry counters, per-scene status, and current_scene_index for the per-scene loop.
"""

from typing import TypedDict, List, Optional


class SceneState(TypedDict):
    scene_id:         str
    title:            str
    narration:        str
    duration_seconds: int
    visual_hint:      str
    component_name:   Optional[str]
    duration_frames:  Optional[int]
    jsx_path:         Optional[str]   # absolute path to written .jsx file
    audio_path:       Optional[str]   # absolute path to written .mp3 file
    retry_count:      int
    status:           str             # "pending" | "done" | "failed"


class VideoState(TypedDict):
    job_id:               str
    topic:                str
    output_dir:           str
    script:               Optional[dict]
    scenes:               List[SceneState]
    current_scene_index:  int
    failed_scenes:        List[str]
    scene_plans:          Optional[dict]
    _current_jsx_code:    Optional[dict]
    final_video_path:     Optional[str]
    thumbnail_path:       Optional[str]
    status:               str       # "running" | "done" | "failed"
    error:                Optional[str]
