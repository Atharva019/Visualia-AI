# Testing Parallel Generation Solutions

This directory contains test scripts to compare two parallel generation strategies.

## 🎯 Test Scripts

### 1. `test_solution1.py` - Per-Scene Parallelism
**Strategy**: Generate code + narration in parallel for EACH scene
- **Expected speedup**: ~2x faster than sequential
- **Best for**: Simpler code, easier debugging
- **Output**: `output_solution1/`

```bash
python test_solution1.py
```

### 2. `test_solution2.py` - Batch Parallelism
**Strategy**: Generate ALL code first, then ALL narration
- **Expected speedup**: ~4-6x faster than sequential
- **Best for**: Maximum speed, many scenes
- **Output**: `output_solution2/`

```bash
python test_solution2.py
```

### 3. `compare_solutions.py` - Run Both & Compare
Runs both solutions sequentially and compares:
- Total execution time
- Files generated
- Performance metrics

```bash
python compare_solutions.py
```

## 📊 What Gets Generated

Each solution generates the same output files:

```
output_solution{1,2}/
  introduction_to_sorting_algorithms_TIMESTAMP/
    ├── plan.json                    # Scene plan
    ├── scene_01_*.py                # Manim code
    ├── scene_01_narration.txt       # Narration script
    ├── scene_01_audio.mp3           # TTS audio
    ├── scene_01_*.mp4               # Rendered video
    ├── scene_01_final.mp4           # Video + audio combined
    ├── scene_02_*                   # ... (repeat for each scene)
    └── TIMING_SOLUTION{1,2}.txt     # Performance metrics
```

## ⚡ Performance Comparison

For a typical 3-scene video (180 seconds):

| Solution | Strategy | Expected Time | Speedup |
|----------|----------|---------------|---------|
| Sequential | One at a time | ~60-90s | 1x |
| Solution 1 | Per-scene parallel | ~30-45s | 2x |
| Solution 2 | Batch parallel | ~15-25s | 4-6x |

## 🔧 Configuration

Both tests use:
- **Topic**: "Introduction to Sorting Algorithms"
- **Duration**: 180 seconds (3 scenes)
- **Domain**: Computer Science
- **Rendering**: Enabled (low quality for speed)
- **Narration**: Enabled (TTS + audio combining)

## 📝 How It Works

### Solution 1: Per-Scene Parallelism

```python
for each scene:
    ┌─────────────────────────────┐
    │ Generate Code  │  Narration │  ← Parallel
    └─────────────────────────────┘
    Generate Audio (sequential)
    Render Video (sequential)
    Combine Video + Audio (sequential)
```

### Solution 2: Batch Parallelism

```python
┌──────────────────────────────────────┐
│ Generate ALL Code (4 workers)       │  ← Parallel
└──────────────────────────────────────┘
┌──────────────────────────────────────┐
│ Generate ALL Narration (4 workers)  │  ← Parallel
└──────────────────────────────────────┘
For each scene:
    Generate Audio (sequential)
    Render Video (sequential)
    Combine Video + Audio (sequential)
```

## 🚀 Quick Start

1. **Test Solution 1** (recommended to start):
   ```bash
   python test_solution1.py
   ```

2. **Test Solution 2** (for comparison):
   ```bash
   python test_solution2.py
   ```

3. **Compare both**:
   ```bash
   python compare_solutions.py
   ```

## 📈 Expected Results

After running both tests, you'll see:
- Timing comparison
- File count verification
- Speedup metrics
- Output directory locations

Both solutions should produce **identical output files**, just with different execution times.

## 🐛 Troubleshooting

If a test fails:
1. Check the console output for error messages
2. Verify Ollama is running: `ollama list`
3. Check TTS service is available
4. Ensure Manim is installed: `manim --version`
5. Look for detailed logs in the output directories

## 💡 Integration

To use these parallel methods in your own code:

```python
from backend.pipeline import Pipeline

pipeline = Pipeline(enable_rendering=True, enable_narration=True)

# Use Solution 1
result = pipeline.run_parallel_v1(
    topic="Your Topic",
    duration=180,
    render=True,
    add_narration=True
)

# Or use Solution 2
result = pipeline.run_parallel_v2(
    topic="Your Topic",
    duration=180,
    render=True,
    add_narration=True
)
```

## 📚 Related Files

- [`backend/pipeline.py`](backend/pipeline.py) - Pipeline with parallel methods
- [`backend/parallel_generation.py`](backend/parallel_generation.py) - Parallel generation functions
- [`IMPROVEMENTS_SUMMARY.md`](IMPROVEMENTS_SUMMARY.md) - Detailed documentation
