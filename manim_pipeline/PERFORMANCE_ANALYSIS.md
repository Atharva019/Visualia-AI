# Pipeline Performance Analysis Summary

## 🔍 Why Your Pipeline is Slow

Based on the code analysis of `backend/pipeline.py`, here's what's happening:

### The Pipeline Flow

```
User Request
    ↓
1. Planner Agent (1 LLM call)          ← 20-60 seconds
    ↓
2. For each scene:
   - Manim Code Agent (1 LLM call)     ← 20-60 seconds per scene
   - Save to file                       ← < 1 second
    ↓
3. Optional: Narration (1 LLM call)    ← 20-60 seconds per scene
4. Optional: TTS (1 API call)          ← 5-15 seconds per scene
5. Optional: Rendering (Manim)         ← 30-120 seconds per scene
```

### Time Breakdown for 180s Video (3 scenes)

**Minimum Configuration** (code generation only):
- Planner: 1 call × 20s = 20s
- Manim Code: 3 calls × 20s = 60s
- **Total: ~80 seconds (1.3 minutes)**

**With Narration**:
- Planner: 20s
- Manim Code: 60s
- Narration: 3 calls × 20s = 60s
- TTS: 3 calls × 10s = 30s
- **Total: ~170 seconds (2.8 minutes)**

**Full Pipeline** (with rendering):
- Planner: 20s
- Manim Code: 60s
- Narration: 60s
- TTS: 30s
- Rendering: 3 × 60s = 180s
- **Total: ~350 seconds (5.8 minutes)**

## 🐌 Current Bottlenecks

### 1. **Sequential LLM Calls** (BIGGEST BOTTLENECK)
```python
# In pipeline.py line 310-315
for i, scene in enumerate(plan.scenes, 1):
    # Each scene waits for previous to complete
    code_output = self.manim_agent.execute(scene, topic)  # 20-60s EACH
```

**Problem**: Scenes are generated one at a time
**Impact**: 3 scenes × 30s = 90s total
**Solution**: Parallel generation could reduce to ~30s

### 2. **Model Loading Overhead**
- First LLM call loads model into memory: +10-30s
- Subsequent calls reuse loaded model: faster

### 3. **Model Size**
- `qwen2.5-coder:7b` = 4-5GB model
- Larger model = slower inference
- CPU inference (no GPU) = 2-3x slower

### 4. **Prompt Complexity**
- Detailed system prompts (good for quality!)
- More tokens to process = slightly slower
- Trade-off: quality vs speed

## 🚀 Optimization Options

### Option 1: Use Smaller Model (EASIEST)
```bash
# Change in config.py or .env
OLLAMA_MODEL=qwen2.5-coder:3b
```
**Impact**: 2-3x faster (10-20s per call instead of 20-60s)
**Trade-off**: Slightly lower code quality

### Option 2: Reduce Test Duration
```python
# For testing, use shorter videos
pipeline.run(topic="Test", duration=60)  # 1-2 scenes instead of 3-6
```
**Impact**: Fewer scenes = fewer LLM calls
**Trade-off**: None for testing

### Option 3: Parallel Scene Generation (ADVANCED)
```python
# Modify pipeline.py to use ThreadPoolExecutor
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor(max_workers=3) as executor:
    futures = [executor.submit(self.manim_agent.execute, scene, topic) 
               for scene in plan.scenes]
    results = [f.result() for f in futures]
```
**Impact**: 3x faster for scene generation
**Trade-off**: More complex code, higher memory usage

### Option 4: GPU Acceleration
```bash
# If you have NVIDIA GPU
# Ollama automatically uses GPU if available
nvidia-smi  # Check if GPU is detected
```
**Impact**: 3-5x faster inference
**Trade-off**: Requires compatible GPU

## 📊 Expected Performance

### Your Current Setup (qwen2.5-coder:7b, CPU)
- **60s video** (1-2 scenes): 1-2 minutes
- **180s video** (2-3 scenes): 2-4 minutes
- **600s video** (6-8 scenes): 5-10 minutes

### With qwen2.5-coder:3b (CPU)
- **60s video**: 30-60 seconds
- **180s video**: 1-2 minutes
- **600s video**: 3-6 minutes

### With GPU (qwen2.5-coder:7b)
- **60s video**: 20-40 seconds
- **180s video**: 40-90 seconds
- **600s video**: 2-4 minutes

## 💡 Recommendations

### For Development/Testing:
1. ✅ Use `qwen2.5-coder:3b` (faster, good enough)
2. ✅ Test with `duration=60` (1-2 scenes)
3. ✅ Disable rendering/narration initially

### For Production:
1. ✅ Use `qwen2.5-coder:7b` (better quality)
2. ✅ Implement parallel scene generation
3. ✅ Use GPU if available
4. ✅ Add progress indicators for better UX

## 🔧 Quick Fix

To make testing faster RIGHT NOW:

```bash
# 1. Switch to smaller model
echo "OLLAMA_MODEL=qwen2.5-coder:3b" > .env

# 2. Pull the model
ollama pull qwen2.5-coder:3b

# 3. Test with short duration
python3 -c "
from backend.pipeline import Pipeline
from backend.agents.schemas import Domain

pipeline = Pipeline()
result = pipeline.run('Test Topic', duration=60, domain=Domain.MATHEMATICS)
print(f'Done! Generated {len(result.scene_files)} files')
"
```

This should complete in **30-90 seconds** instead of 2-4 minutes.
