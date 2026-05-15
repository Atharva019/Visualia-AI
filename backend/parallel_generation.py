"""
Parallel Scene Generation - Complete Pipeline Integration

This module provides two parallel generation strategies with full support for:
- Manim code generation
- Narration script generation
- TTS audio generation
- Video rendering
- Video + audio combining

Both solutions produce identical output files, just with different parallelization strategies.
Modified to support Narration-First synchronization.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import List, Tuple, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


# ============================================================
# SOLUTION 1: Per-Scene Parallelism (RECOMMENDED)
# ============================================================

def generate_scene_parallel_v1(
    pipeline,
    scene,
    scene_index: int,
    topic: str,
    project_dir: Path,
    add_narration: bool = True,
    render: bool = False,
    quality: str = "low"
) -> Dict[str, Any]:
    """
    Generate narration and audio first, then Manim code using the exact duration,
    then optionally render and combine.
    
    Args:
        pipeline: Pipeline instance with agents
        scene: SceneBreakdown object
        scene_index: Scene number (1-indexed)
        topic: Video topic
        project_dir: Output directory
        add_narration: Whether to generate narration
        render: Whether to render video
        quality: Rendering quality ("low", "medium", "high")
    
    Returns:
        Dict with paths: {
            'code': Path,
            'narration': Path or None,
            'audio': Path or None,
            'video': Path or None,
            'final': Path or None
        }
    """
    logger.info(f"\n--- Scene {scene_index}: {scene.title} ---")
    
    result = {
        'code': None,
        'narration': None,
        'audio': None,
        'video': None,
        'final': None
    }
    
    script = None
    audio_path = None
    duration = None

    # ========================================
    # STEP 1: Generate Narration (if enabled)
    # ========================================
    if add_narration and pipeline.narration_agent:
        try:
            logger.info(f"🎙️  Generating narration...")
            script = pipeline.narration_agent.execute(scene, topic)
            
            # Save narration script
            script_filename = f"scene_{scene_index:02d}_narration.txt"
            narration_filepath = project_dir / script_filename
            with open(narration_filepath, "w") as f:
                f.write(script)
            result['narration'] = narration_filepath
            logger.info(f"✅ Saved narration: {script_filename}")
            
            # ========================================
            # STEP 2: Generate Audio -> Get Exact Duration
            # ========================================
            if pipeline.tts:
                logger.info(f"🔊 Generating audio...")
                audio_file = project_dir / f"scene_{scene_index:02d}_audio.mp3"
                audio_path, duration = pipeline.tts.generate_audio(script, audio_file)
                result['audio'] = audio_path
                logger.info(f"✅ Generated audio: {audio_path.name} ({duration}s)")
        except Exception as e:
            logger.error(f"❌ Narration/Audio generation failed: {e}")

    # ========================================
    # STEP 3: Generate Manim Code (SYNCED)
    # ========================================
    logger.info(f"🎨 Generating Manim code...")
    try:
        # Use exact duration and narration for sync if available
        code_output = pipeline.manim_agent.execute_with_retry(
            scene, 
            topic, 
            narration=script, 
            exact_duration=duration
        )
        
        # Save Manim code
        filename = f"scene_{scene_index:02d}_{code_output.scene_name}.py"
        code_filepath = project_dir / filename
        with open(code_filepath, "w") as f:
            f.write(code_output.code)
        result['code'] = code_filepath
        logger.info(f"✅ Saved code: {filename}")
    except Exception as e:
        logger.error(f"❌ Code generation failed: {e}")
        logger.error(f"   Error type: {type(e).__name__}")
        import traceback
        logger.error(f"   Traceback: {traceback.format_exc()}")
        raise  # Re-raise to see full error
        return result

    # ========================================
    # STEP 4: Render Video (if enabled)
    # ========================================
    if render and pipeline.renderer and result['code']:
        try:
            logger.info(f"🎬 Rendering video...")
            video = pipeline.renderer.render_scene(
                result['code'],
                class_name=code_output.scene_name,
                quality=quality
            )
            result['video'] = video
            logger.info(f"✅ Rendered video: {video.name}")
            
            # ========================================
            # STEP 5: Combine Video + Audio (if both exist)
            # ========================================
            if result['audio'] and pipeline.combiner:
                try:
                    logger.info(f"🎞️  Combining video + audio...")
                    final_file = project_dir / f"scene_{scene_index:02d}_final.mp4"
                    pipeline.combiner.combine(
                        video,
                        result['audio'],
                        final_file,
                        strategy="audio",
                        target_duration=duration
                    )
                    result['final'] = final_file
                    logger.info(f"✅ Created final video: {final_file.name}")
                except Exception as e:
                    logger.error(f"❌ Combining failed: {e}")
        except Exception as e:
            logger.error(f"❌ Rendering failed: {e}")
    
    return result


# ============================================================
# SOLUTION 2: Full Batch Parallelism (MAXIMUM SPEED)
# ============================================================

def generate_all_scenes_parallel_v2(
    pipeline,
    scenes: List,
    topic: str,
    project_dir: Path,
    add_narration: bool = True,
    render: bool = False,
    quality: str = "low",
    max_workers: int = 4
) -> Dict[str, List[Path]]:
    """
    Restructured for Narration-First synchronization:
    Phase 1: Generate ALL narration (PARALLEL)
    Phase 2: Generate ALL audio (PARALLEL) -> Store exact durations
    Phase 3: Generate ALL Manim code (PARALLEL) -> Use durations/narration
    Phase 4: Render ALL videos (SEQUENTIAL)
    Phase 5: Combine ALL (SEQUENTIAL)
    """
    results = {
        'code': [],
        'narration': [],
        'audio': [],
        'video': [],
        'final': []
    }
    
    # Store intermediate results for syncing
    narration_scripts = {}
    timed_snippets = {}  # {scene_index: list[dict]}
    audio_durations = {}
    audio_paths = {}
    
    # ========================================
    # PHASE 1: Generate ALL narration (PARALLEL)
    # ========================================
    if add_narration and pipeline.narration_agent:
        logger.info(f"\n🎙️  PHASE 1: Generating narration for {len(scenes)} scenes...")
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            narration_futures = {
                executor.submit(pipeline.narration_agent.execute, scene, topic): i
                for i, scene in enumerate(scenes, 1)
            }
            
            for future in as_completed(narration_futures):
                i = narration_futures[future]
                try:
                    script = future.result()
                    narration_scripts[i] = script
                    logger.info(f"✅ Scene {i}/{len(scenes)}: Narration generated")
                except Exception as e:
                    logger.error(f"❌ Scene {i} narration generation failed: {e}")
        
        # Save all narration files in order
        for i in sorted(narration_scripts.keys()):
            script = narration_scripts[i]
            filename = f"scene_{i:02d}_narration.txt"
            filepath = project_dir / filename
            with open(filepath, "w") as f:
                f.write(script)
            results['narration'].append(filepath)
            logger.info(f"💾 Saved: {filename}")
            
        # ========================================
        # PHASE 2: Generate ALL audio (PARALLEL) -> Store exact durations
        # ========================================
        if narration_scripts and pipeline.tts:
            logger.info(f"\n🔊 PHASE 2: Generating timed audio for {len(narration_scripts)} scenes...")
            
            def process_scene_audio(i, script):
                # 1. Split into sentences
                sentences = pipeline.narration_agent.split_into_sentences(script)
                
                # 2. Generate timed snippets
                snippets = pipeline.tts.generate_timed_sentences(
                    sentences=sentences,
                    output_dir=project_dir,
                    scene_index=i
                )
                
                # 3. Merge snippets into single scene audio
                output_path = project_dir / f"scene_{i:02d}_audio.mp3"
                snippet_paths = [s['path'] for s in snippets]
                total_duration = pipeline.tts.merge_audio_files(snippet_paths, output_path)
                
                return i, snippets, output_path, total_duration

            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                audio_futures = {
                    executor.submit(process_scene_audio, i, narration_scripts[i]): i
                    for i in sorted(narration_scripts.keys())
                }
                
                for future in as_completed(audio_futures):
                    i = audio_futures[future]
                    try:
                        i, snippets, audio_path_scene, duration = future.result()
                        timed_snippets[i] = snippets
                        audio_paths[i] = audio_path_scene
                        audio_durations[i] = duration
                        results['audio'].append(audio_path_scene)
                        logger.info(f"✅ Scene {i}: Audio generated & merged ({duration}s)")
                    except Exception as e:
                        logger.error(f"❌ Scene {i} audio generation failed: {e}")

    # ========================================
    # PHASE 3: Generate ALL Manim code (PARALLEL)
    # ========================================
    logger.info(f"\n🎨 PHASE 3: Generating synced Manim code for {len(scenes)} scenes...")
    
    code_outputs = {}
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        code_futures = {
            executor.submit(
                pipeline.manim_agent.execute_with_retry, 
                scene, 
                topic,
                narration=narration_scripts.get(i),
                exact_duration=audio_durations.get(i),
                timed_snippets=timed_snippets.get(i)
            ): i
            for i, scene in enumerate(scenes, 1)
        }
        
        for future in as_completed(code_futures):
            i = code_futures[future]
            try:
                code_output = future.result()
                code_outputs[i] = code_output
                logger.info(f"✅ Scene {i}/{len(scenes)}: Code generated")
            except Exception as e:
                logger.error(f"❌ Scene {i} code generation failed: {e}")
    
    # Save all code files in order
    temp_code_files = {}
    for i in sorted(code_outputs.keys()):
        code_output = code_outputs[i]
        filename = f"scene_{i:02d}_{code_output.scene_name}.py"
        filepath = project_dir / filename
        with open(filepath, "w") as f:
            f.write(code_output.code)
        temp_code_files[i] = filepath
        results['code'].append(filepath)
        logger.info(f"💾 Saved: {filename}")
    
    # ========================================
    # PHASE 4: Render ALL videos (SEQUENTIAL)
    # ========================================
    video_paths = {}
    if render and pipeline.renderer and results['code']:
        logger.info(f"\n🎬 PHASE 4: Rendering {len(results['code'])} videos...")
        
        # Iterating through sorted indices to maintain order
        for i in sorted(temp_code_files.keys()):
            code_file = temp_code_files[i]
            try:
                code_output = code_outputs[i]
                video = pipeline.renderer.render_scene(
                    code_file,
                    class_name=code_output.scene_name,
                    quality=quality
                )
                video_paths[i] = video
                results['video'].append(video)
                logger.info(f"✅ Scene {i}: Video rendered")
            except Exception as e:
                logger.error(f"❌ Scene {i} rendering failed: {e}")
    
    # ========================================
    # PHASE 5: Combine ALL video + audio (SEQUENTIAL)
    # ========================================
    if video_paths and audio_paths and pipeline.combiner:
        logger.info(f"\n🎞️  PHASE 5: Combining {len(video_paths)} videos with audio...")
        
        # Combine using the dictionaries to ensure perfect alignment by scene index
        for i in sorted(video_paths.keys()):
            if i in audio_paths:
                video = video_paths[i]
                audio = audio_paths[i]
                try:
                    final_file = project_dir / f"scene_{i:02d}_final.mp4"
                    pipeline.combiner.combine(
                        video,
                        audio,
                        final_file,
                        strategy="audio",
                        target_duration=audio_durations.get(i)
                    )
                    results['final'].append(final_file)
                    logger.info(f"✅ Scene {i}: Final video created")
                except Exception as e:
                    logger.error(f"❌ Scene {i} combining failed: {e}")
    
    return results
    
    return results
