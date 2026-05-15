# Visualia Remotion Pipeline 🎬🚀

This pipeline generates educational videos using **Remotion** (React/JSX) for animations, **LangGraph** for agent orchestration, and **Edge-TTS** for narration.

## 🏗 Architecture

The pipeline follows a multi-agent workflow:
`Topic → Script Agent → Scene Planner → Code Gen → Reviewer → TTS → Renderer → Thumbnail`

## 🚀 Quick Start

### 1. Prerequisites
- **Python 3.10+**
- **Node.js 18+**
- **FFmpeg**
- **Ollama** (with `mistral3:14b` or similar model)

### 2. Installation
```bash
# Install Python dependencies
pip install -r requirements.txt

# Install Remotion dependencies
cd remotion_project
npm install
cd ..
```

### 3. Usage
```bash
# Run the pipeline via CLI
python -m orchestrator.pipeline "Your Topic Here"

# Run the API server
python -m api.main
```

## ⚙️ Configuration
Edit `config.py` to customize:
- `MODEL_NAME`: LLM model to use.
- `FPS`: Frames per second (default: 30).
- `WIDTH` & `HEIGHT`: Video resolution.
- `TTS_VOICE`: The voice for narration.

## 📁 Output
Results are saved in `output/{topic}_{timestamp}/`.
- `final_video.mp4`: The rendered video.
- `script.json`: The generated script and scene plan.
- `scenes/`: Individual JSX scenes and audio files.
