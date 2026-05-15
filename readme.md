# Visualia AI Agent 🎬🧠

Visualia AI Agent is a multi-agent platform that generates high-quality educational videos using AI. The project contains **two independent pipelines**:

| Pipeline | Engine | Status |
|---|---|---|
| `remotion_pipeline/` | Remotion (React/JSX) | ✅ Active |
| `manim_pipeline/` | Manim (Python) | 📦 Legacy backup |

---

## 🚀 Remotion Pipeline (New)

The new pipeline uses **Remotion** (React/JSX) for animations, **LangGraph** for agent orchestration, and **Edge-TTS** for narration.

### Architecture

```
Topic → Script Agent → Scene Planner → Code Gen → Reviewer → TTS → Renderer → Thumbnail
```

### Quick Start

```bash
cd remotion_pipeline

# Install Python deps
pip install -r requirements.txt

# Install Remotion deps
cd remotion_project && npm install && cd ..

# Run via CLI
python -m orchestrator.pipeline "The Pythagorean Theorem"

# Or run the API server
python -m api.main
# POST http://localhost:8000/generate {"topic": "Binary Search Trees"}
```

### Configuration

Edit `remotion_pipeline/config.py`:

| Setting | Default |
|---|---|
| `MODEL_NAME` | `mistral3:14b` |
| `FPS` | `30` |
| `WIDTH × HEIGHT` | `1920 × 1080` |
| `MAX_RETRY_ATTEMPTS` | `3` |
| `TTS_VOICE` | `en-US-AriaNeural` |

### Output Structure

```
output/{topic_slug}_{timestamp}/
├── script.json          # Script + scene plan
├── scenes/
│   ├── scene_01.jsx     # Remotion component
│   ├── scene_01.mp3     # Edge-TTS audio
│   └── ...
├── final_video.mp4      # 1080p rendered video
└── thumbnail.jpg        # Extracted thumbnail
```

---

## 📦 Manim Pipeline (Legacy)

The original pipeline uses **Manim** for animations. See [`manim_pipeline/README.md`](manim_pipeline/README.md) for full instructions.

```bash
cd manim_pipeline
pip install -r requirements.txt
python3 test_sync_v2.py
```

> **Note:** To backup the old pipeline files, run: `bash backup_manim_pipeline.sh`

---

## Prerequisites

- **Python 3.10+**
- **Node.js 18+** (for Remotion)
- **FFmpeg** (for audio/video processing)
- **Ollama** (with `mistral3:14b` loaded)

## License

MIT License
