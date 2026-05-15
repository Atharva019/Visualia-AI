# Manim Pipeline (Legacy)

This directory contains the original Manim-based video generation pipeline.

## Overview

The Manim pipeline uses a multi-agent architecture to generate educational videos:

1. **Planning** — `PlannerAgent` breaks topics into scenes
2. **Narration** — `NarrationAgent` writes educational scripts
3. **Audio** — `TTSService` generates audio via Edge-TTS
4. **Code Generation** — `ManimCodeAgent` creates Python/Manim code
5. **Rendering** — `Renderer` executes Manim to produce video
6. **Combination** — `VideoCombiner` merges scenes into final video

## Prerequisites

- Python 3.10+
- FFmpeg
- Manim Community Edition
- Ollama (with a model loaded)

## Setup

```bash
cd manim_pipeline
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
# Configure .env (copy from .env.example)
cp .env.example .env

# Run the end-to-end test
python3 test_sync_v2.py
```

Output will be generated in `test_sync_output/`.

## Key Files

| File | Purpose |
|---|---|
| `backend/pipeline.py` | Main orchestrator |
| `backend/agents/planner.py` | Scene planning agent |
| `backend/agents/manim_code.py` | Manim code generation |
| `backend/narration.py` | Narration script generation |
| `backend/tts.py` | Text-to-speech (Edge-TTS) |
| `backend/renderer.py` | Manim rendering |
| `backend/video_combiner.py` | FFmpeg scene merging |
| `backend/config.py` | Pydantic settings |

> **Note:** This is a frozen snapshot of the old pipeline. Do not modify these files.
