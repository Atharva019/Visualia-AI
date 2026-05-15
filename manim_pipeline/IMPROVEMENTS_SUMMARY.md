# Manim Agent Improvements & Parallel Generation Guide

## ✅ Manim Agent Prompt Enhancements

### Issues Fixed

1. **❌ Online Image URLs**
   - **Problem**: Model was generating code with `ImageMobject("https://...")` which fails offline
   - **Solution**: Added strict prohibition against online URLs and external resources
   - **New Approach**: Use Manim's built-in shapes (Circle, Rectangle, VGroup) to create visual representations

2. **❌ Deprecated Syntax**
   - **Problem**: Model trained on pre-2023 Manim syntax
   - **Solution**: Updated prompt to explicitly use Manim Community Edition v0.17.0+ syntax
   - **Examples**: 
     - ✅ `Circle(radius=1, color=BLUE, fill_opacity=0.5)` 
     - ❌ `Circle(radius=1).set_color(BLUE)` on ImageMobject

3. **❌ ImageMobject Usage**
   - **Problem**: `ImageMobject` doesn't work well for programmatic generation
   - **Solution**: Completely banned `ImageMobject` from generated code
   - **Alternative**: Create visual representations using shapes, text, and math objects

### New Capabilities

#### Example: Brain Representation (Without Images)
```python
# Instead of ImageMobject("brain.png"), generate:
left_hemisphere = Circle(radius=1.2, color=PINK, fill_opacity=0.3)
right_hemisphere = Circle(radius=1.2, color=PINK, fill_opacity=0.3)
brain = VGroup(left_hemisphere, right_hemisphere)
connections = VGroup(*[Line(...) for _ in range(5)])
```

#### Enhanced Prompt Features

- **Strict Prohibitions Section**: Clear list of what NOT to do
- **Modern Syntax Examples**: All examples use v0.17.0+ syntax
- **Visual Creation Guide**: How to create complex visuals without images
- **Extended Object Library**: More shapes, animations, and positioning methods
- **Color Gradients**: BLUE_A through BLUE_E for richer visuals

---

## 🚀 Parallel Scene & Narration Generation

### Current Implementation (Sequential)

```python
for i, scene in enumerate(plan.scenes, 1):
    # 1. Generate Manim code (takes ~5-10s)
    code_output = self.manim_agent.execute(scene, topic)
    
    # 2. Generate narration (takes ~5-10s)
    script = self.narration_agent.execute(scene, topic)
    
    # Total: ~10-20s per scene
```

**Problem**: For 6 scenes, this takes 60-120 seconds sequentially.

### Solution 1: Per-Scene Parallelism (Recommended)

Generate Manim code and narration **simultaneously for each scene**:

```python
from concurrent.futures import ThreadPoolExecutor

for i, scene in enumerate(plan.scenes, 1):
    with ThreadPoolExecutor(max_workers=2) as executor:
        # Submit both tasks in parallel
        code_future = executor.submit(self.manim_agent.execute, scene, topic)
        narration_future = executor.submit(self.narration_agent.execute, scene, topic)
        
        # Wait for both to complete
        code_output = code_future.result()
        script = narration_future.result()
        
        # Save both results
        # ... (save code and narration)
```

**Benefits**:
- ⚡ 2x faster per scene (5-10s instead of 10-20s)
- 🎯 Complete one scene at a time
- 🛡️ Easier error handling per scene

### Solution 2: Full Batch Parallelism (Maximum Speed)

Generate **all Manim code first**, then **all narration**:

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

# Phase 1: Generate ALL Manim code in parallel
code_outputs = {}
with ThreadPoolExecutor(max_workers=4) as executor:
    code_futures = {
        executor.submit(self.manim_agent.execute, scene, topic): (i, scene)
        for i, scene in enumerate(plan.scenes, 1)
    }
    
    for future in as_completed(code_futures):
        i, scene = code_futures[future]
        code_outputs[i] = future.result()

# Phase 2: Generate ALL narration in parallel
narration_outputs = {}
with ThreadPoolExecutor(max_workers=4) as executor:
    narration_futures = {
        executor.submit(self.narration_agent.execute, scene, topic): (i, scene)
        for i, scene in enumerate(plan.scenes, 1)
    }
    
    for future in as_completed(narration_futures):
        i, scene = narration_futures[future]
        narration_outputs[i] = future.result()
```

**Benefits**:
- ⚡⚡ Maximum speed (4x faster with 4 workers)
- 🔄 Better CPU utilization
- 📊 Progress tracking per phase

**Trade-offs**:
- More complex error handling
- Higher memory usage (all results in memory)
- Can't start rendering until all code is generated

### Solution 3: Async/Await (Modern Python)

Requires refactoring LLM service to be async:

```python
import asyncio

async def generate_scene(scene, topic):
    # Run both in parallel using asyncio
    code_task = asyncio.create_task(self.manim_agent.execute_async(scene, topic))
    narration_task = asyncio.create_task(self.narration_agent.execute_async(scene, topic))
    
    code_output, script = await asyncio.gather(code_task, narration_task)
    return code_output, script

# Run all scenes
results = await asyncio.gather(*[
    generate_scene(scene, topic) for scene in plan.scenes
])
```

**Benefits**:
- 🎯 Modern Python approach
- 🔄 Better for I/O-bound operations (LLM API calls)
- 📈 Scales well

**Trade-offs**:
- Requires async LLM service
- More complex refactoring needed

---

## 📊 Performance Comparison

| Approach | 6 Scenes | Complexity | Best For |
|----------|----------|------------|----------|
| **Sequential** | 60-120s | Low | Simple pipelines |
| **Per-Scene Parallel** | 30-60s | Medium | Balanced approach |
| **Batch Parallel** | 15-30s | High | Maximum speed |
| **Async** | 15-30s | Very High | Modern codebases |

---

## 🎯 Recommendation

**Start with Solution 1 (Per-Scene Parallelism)**:
- Easy to implement
- 2x speed improvement
- Minimal code changes
- Good error handling

**Upgrade to Solution 2 (Batch Parallelism)** if:
- You need maximum speed
- You have many scenes (10+)
- You can handle batch error recovery

---

## 📝 Implementation Checklist

- [x] Enhanced Manim agent prompt
- [x] Removed online image URLs
- [x] Added modern Manim syntax (v0.17.0+)
- [x] Added visual creation examples
- [ ] Implement parallel generation (choose solution)
- [ ] Test with sample scenes
- [ ] Update pipeline documentation

---

## 🔗 Related Files

- [`backend/agents/manim_code.py`](backend/agents/manim_code.py) - Enhanced Manim agent
- [`backend/pipeline.py`](backend/pipeline.py) - Pipeline orchestrator (lines 310-386)
- [`backend/narration.py`](backend/narration.py) - Narration agent

---

## 📚 Additional Resources

- [Manim Community Edition Docs](https://docs.manim.community/)
- [Python ThreadPoolExecutor](https://docs.python.org/3/library/concurrent.futures.html)
- [Python asyncio](https://docs.python.org/3/library/asyncio.html)
