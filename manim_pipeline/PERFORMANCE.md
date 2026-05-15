# Pipeline Performance Analysis

## Why the Pipeline Takes Time

### Main Bottleneck: LLM Inference ⏱️

The pipeline makes **multiple LLM calls**, and each call takes time:

1. **Planner Agent** → 1 LLM call
   - Generates the scene breakdown
   - ~15-60 seconds depending on model/hardware

2. **Manim Code Agent** → N LLM calls (one per scene)
   - For 180s duration → typically 2-3 scenes
   - Each scene: ~15-60 seconds
   - Total: 30-180 seconds for all scenes

### Total Expected Time

For a 180-second (3-minute) video:
- **Planner**: 15-60s
- **Code Generation** (3 scenes): 45-180s
- **Total**: **1-4 minutes**

For a 600-second (10-minute) video:
- **Planner**: 15-60s
- **Code Generation** (6-8 scenes): 90-480s
- **Total**: **2-9 minutes**

## Factors Affecting Speed

### 1. Model Size 🤖
- `qwen2.5-coder:3b` → Faster (~10-20s per call)
- `qwen2.5-coder:7b` → Medium (~20-40s per call)
- `qwen2.5-coder:14b` → Slower (~40-90s per call)

### 2. Hardware 💻
- **CPU only**: Slow (30-60s per call)
- **GPU (4GB)**: Medium (15-30s per call)
- **GPU (8GB+)**: Fast (5-15s per call)

### 3. First Call Overhead 🐌
- First LLM call loads the model into memory
- Can add 10-30 seconds
- Subsequent calls are faster

### 4. Number of Scenes 📊
- More scenes = more LLM calls
- Linear scaling: 3 scenes = 3x time

## Optimization Strategies

### Quick Wins 🚀

1. **Use Smaller Model**
   ```python
   # In config.py or .env
   OLLAMA_MODEL=qwen2.5-coder:3b
   ```
   - 2-3x faster
   - Still good quality for educational content

2. **Reduce Duration for Testing**
   ```python
   pipeline.run(topic="Test", duration=60)  # Just 1-2 scenes
   ```

3. **Lower Temperature**
   ```python
   # In llm.py, reduce temperature for faster inference
   temperature=0.1  # More deterministic, slightly faster
   ```

### Advanced Optimizations 🔧

1. **Parallel Scene Generation**
   - Generate code for multiple scenes simultaneously
   - Requires threading/async
   - Can reduce total time by 50-70%

2. **Caching**
   - Cache common scene patterns
   - Reuse similar code structures
   - Useful for similar topics

3. **Streaming Responses**
   - Start processing code as it's generated
   - Better user experience (progress updates)

4. **GPU Acceleration**
   - Use CUDA/ROCm if available
   - 3-5x faster inference

## Current Performance Baseline

Run `python3 analyze_performance.py` to measure your system's performance.

Expected results:
- **Good**: < 2 minutes for 3 scenes
- **Acceptable**: 2-4 minutes for 3 scenes  
- **Slow**: > 4 minutes for 3 scenes

If slow, consider:
1. Switching to `qwen2.5-coder:3b`
2. Using GPU if available
3. Reducing test duration to 60-120s
