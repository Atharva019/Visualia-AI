"""
Pipeline Orchestrator - Connects All Agents

WHY THIS MODULE:
- Coordinates multiple agents working together
- Manages data flow between agents
- Handles errors gracefully
- Organizes output files
- Provides single entry point for video generation

WHAT IT DOES:
Input: Topic name + duration
Output: Complete set of Manim scene files

HOW IT WORKS:
1. Create project directory
2. Run Planner Agent → get scene breakdown
3. For each scene: Run Manim Code Agent → get Python code
4. Save all code to organized files
5. Return summary of what was generated

USAGE:
    from backend.pipeline import Pipeline
    
    pipeline = Pipeline()
    result = pipeline.run("Pythagorean Theorem", 600)
    
    # Result contains:
    # - project_dir: where files are saved
    # - plan: the scene breakdown
    # - scene_files: list of generated .py files
"""

import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
import json

from backend.agents.planner import PlannerAgent
from backend.agents.manim_code import ManimCodeAgent
from backend.agents.schemas import PlannerInput, Domain
from backend.narration import NarrationAgent
from backend.tts import TTSService, TTSError
from backend.renderer import Renderer, RenderError
from backend.video_combiner import VideoCombiner, CombinerError

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PipelineResult:
    """
    Result of pipeline execution.
    
    WHY A CLASS:
    - Structured return value
    - Easy to extend with more fields
    - Type hints for IDE support
    """
    def __init__(
        self,
        project_dir: Path,
        plan: Any,
        scene_files: List[Path],
        success: bool = True,
        error: str = None
    ):
        self.project_dir = project_dir
        self.plan = plan
        self.scene_files = scene_files
        self.success = success
        self.error = error
    
    def __str__(self):
        if self.success:
            return f"✅ Success! Generated {len(self.scene_files)} scenes in {self.project_dir}"
        else:
            return f"❌ Failed: {self.error}"


class Pipeline:
    """
    Orchestrates the complete video generation pipeline.
    
    ARCHITECTURE:
    
    User Input (topic, duration)
        ↓
    Pipeline.run()
        ↓
    ┌─────────────────────────────┐
    │ 1. Create Project Directory │
    └─────────────────────────────┘
        ↓
    ┌─────────────────────────────┐
    │ 2. Planner Agent            │
    │    - Generate scene plan    │
    │    - Save plan.json         │
    └─────────────────────────────┘
        ↓
    ┌─────────────────────────────┐
    │ 3. For Each Scene:          │
    │    - Manim Code Agent       │
    │    - Generate Python code   │
    │    - Save scene_N.py        │
    └─────────────────────────────┘
        ↓
    PipelineResult
        - project_dir
        - plan
        - scene_files[]
    
    ERROR HANDLING:
    - Planner fails → Stop immediately (no scenes to generate)
    - Scene N fails → Log error, continue with other scenes
    - File save fails → Stop (can't proceed without files)
    """
    
    def __init__(self, output_dir: str = "output", enable_rendering: bool = False, enable_narration: bool = False):
        """
        Initialize the pipeline.
        
        Args:
            output_dir: Base directory for all generated projects
            enable_rendering: If True, initialize rendering modules
            enable_narration: If True, initialize narration modules
        
        WHY INITIALIZE AGENTS HERE:
        - Reuse LLM connections (faster)
        - Single initialization (not per-scene)
        - Easier to mock for testing
        
        WHY CONDITIONAL INITIALIZATION:
        - Rendering/narration modules optional (faster startup if not needed)
        - Graceful degradation if dependencies missing
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Initialize core agents (always needed)
        logger.info("🔧 Initializing pipeline...")
        self.planner = PlannerAgent()
        self.manim_agent = ManimCodeAgent()
        
        # Initialize rendering modules (optional)
        self.renderer = None
        if enable_rendering:
            try:
                self.renderer = Renderer(preview=False)
                logger.info("✅ Renderer initialized")
            except Exception as e:
                logger.warning(f"⚠️  Renderer initialization failed: {e}")
        
        # Initialize narration modules (optional)
        self.narration_agent = None
        self.tts = None
        self.combiner = None
        if enable_narration:
            try:
                self.narration_agent = NarrationAgent()
                self.tts = TTSService()
                logger.info("✅ Narration modules initialized")
            except Exception as e:
                logger.warning(f"⚠️  Narration initialization failed: {e}")
        
        # Initialize video combiner (needed if both rendering and narration)
        if enable_rendering and enable_narration:
            try:
                self.combiner = VideoCombiner()
                logger.info("✅ Video combiner initialized")
            except Exception as e:
                logger.warning(f"⚠️  Video combiner initialization failed: {e}")
        
        logger.info("✅ Pipeline ready!")
    
    def _create_project_dir(self, topic: str) -> Path:
        """
        Create organized project directory.
        
        Args:
            topic: Video topic
        
        Returns:
            Path: Project directory
        
        STRUCTURE:
            output/
              pythagorean_theorem_20260131_125900/
                plan.json
                scene_1_*.py
                scene_2_*.py
                ...
        
        WHY TIMESTAMP:
        - Multiple runs don't conflict
        - Easy to find latest
        - Audit trail
        """
        # Sanitize topic for directory name
        safe_topic = "".join(
            c if c.isalnum() or c in (' ', '_') else ''
            for c in topic.lower()
        ).replace(' ', '_')
        
        # Add timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dir_name = f"{safe_topic}_{timestamp}"
        
        # Create directory
        project_dir = self.output_dir / dir_name
        project_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"📁 Created project directory: {project_dir}")
        return project_dir
    
    def _save_plan(self, plan: Any, project_dir: Path) -> None:
        """
        Save plan to JSON file.
        
        Args:
            plan: PlannerOutput
            project_dir: Project directory
        
        WHY SAVE PLAN:
        - Debugging (see what was planned)
        - Reproducibility (regenerate same scenes)
        - Audit trail (what did AI decide?)
        """
        plan_file = project_dir / "plan.json"
        
        # Convert Pydantic model to dict
        plan_dict = plan.model_dump()
        
        with open(plan_file, "w") as f:
            json.dump(plan_dict, f, indent=2)
        
        logger.info(f"💾 Saved plan to: {plan_file}")
    
    def run(
        self,
        topic: str,
        duration: int = 600,
        domain: Domain = Domain.MATHEMATICS,
        render: bool = False,
        add_narration: bool = False,
        quality: str = "low"
    ) -> PipelineResult:
        """
        Run the complete pipeline.
        
        Args:
            topic: Educational topic
            duration: Target duration in seconds
            domain: Subject domain
            render: If True, render videos with Manim
            add_narration: If True, generate narration and audio
            quality: Rendering quality ("low", "medium", "high")
        
        Returns:
            PipelineResult: Contains project_dir, plan, scene_files
        
        FLOW:
        1. Create project directory
        2. Generate scene plan (Planner Agent)
        3. Save plan to JSON
        4. For each scene:
           a. Generate Manim code (Manim Code Agent)
           b. Save to .py file
        5. Return result
        
        ERROR HANDLING:
        - Planner fails → Return error result
        - Scene fails → Log, continue with others
        - All scenes fail → Return error result
        """
        logger.info("=" * 60)
        logger.info(f"🎬 STARTING PIPELINE: {topic}")
        logger.info(f"   Duration: {duration}s")
        logger.info(f"   Domain: {domain.value}")
        logger.info("=" * 60)
        
        try:
            # Step 1: Create project directory
            project_dir = self._create_project_dir(topic)
            
            # Step 2: Generate plan
            logger.info("\n📋 STEP 1: Planning scenes...")
            planner_input = PlannerInput(
                topic=topic,
                domain=domain,
                target_duration=duration
            )
            
            plan = self.planner.execute(planner_input)
            logger.info(f"✅ Generated plan with {len(plan.scenes)} scenes")
            
            # Save plan
            self._save_plan(plan, project_dir)
            
            # Step 3: Generate code for each scene
            logger.info(f"\n🎨 STEP 2: Generating code for {len(plan.scenes)} scenes...")
            scene_files = []
            narration_files = []
            audio_files = []
            video_files = []
            final_videos = []
            failed_scenes = []
            
            for i, scene in enumerate(plan.scenes, 1):
                logger.info(f"\n--- Scene {i}/{len(plan.scenes)}: {scene.title} ---")
                
                try:
                    script = None
                    duration = None
                    
                    # Step 3a: Generate narration (if enabled)
                    if add_narration and self.narration_agent and self.tts:
                        try:
                            logger.info(f"🎙️  Generating narration...")
                            script = self.narration_agent.execute(scene, topic)
                            
                            script_file = project_dir / f"scene_{i:02d}_narration.txt"
                            with open(script_file, "w") as f:
                                f.write(script)
                            narration_files.append(script_file)
                            
                            audio_file = project_dir / f"scene_{i:02d}_audio.mp3"
                            _, duration = self.tts.generate_audio(script, audio_file)
                            audio_files.append(audio_file)
                            logger.info(f"✅ Generated narration and audio ({duration}s)")
                        except Exception as e:
                            logger.error(f"❌ Narration failed: {e}")

                    # Step 3b: Generate code with retry mechanism (SYNCED)
                    code_output = self.manim_agent.execute_with_retry(
                        scene, 
                        topic,
                        narration=script,
                        exact_duration=duration
                    )
                    
                    filename = f"scene_{i:02d}_{code_output.scene_name}.py"
                    filepath = project_dir / filename
                    with open(filepath, "w") as f:
                        f.write(code_output.code)
                    
                    scene_files.append(filepath)
                    logger.info(f"✅ Saved: {filename}")
                    
                    # Step 3b: Render video (if enabled)
                    if render and self.renderer:
                        try:
                            logger.info(f"🎬 Rendering video...")
                            video = self.renderer.render_scene(
                                filepath,
                                class_name=code_output.scene_name,
                                quality=quality
                            )
                            video_files.append(video)
                            logger.info(f"✅ Rendered video")
                            
                            # Step 3c: Combine video + audio (if both enabled)
                            if add_narration and len(audio_files) == i and self.combiner:
                                try:
                                    logger.info(f"🎬 Combining video + audio...")
                                    final_file = project_dir / f"scene_{i:02d}_final.mp4"
                                    self.combiner.combine(
                                        video,
                                        audio_files[-1],
                                        final_file,
                                        strategy="shortest"
                                    )
                                    final_videos.append(final_file)
                                    logger.info(f"✅ Created final video with narration")
                                except CombinerError as e:
                                    logger.error(f"❌ Combining failed: {e}")
                        
                        except RenderError as e:
                            logger.error(f"❌ Rendering failed: {e}")
                    
                except Exception as e:
                    logger.error(f"❌ Scene {i} failed: {e}")
                    failed_scenes.append((i, scene.title, str(e)))
                    # Continue with other scenes
            
            # Step 4: Summary
            logger.info("\n" + "=" * 60)
            logger.info("📊 PIPELINE SUMMARY")
            logger.info("=" * 60)
            logger.info(f"✅ Successful scenes: {len(scene_files)}/{len(plan.scenes)}")
            
            if failed_scenes:
                logger.warning(f"⚠️  Failed scenes: {len(failed_scenes)}")
                for i, title, error in failed_scenes:
                    logger.warning(f"   - Scene {i} ({title}): {error}")
            
            logger.info(f"\n📁 Output directory: {project_dir}")
            logger.info(f"📄 Generated files:")
            for filepath in scene_files:
                logger.info(f"   - {filepath.name}")
            
            if narration_files:
                logger.info(f"\n🎙️  Narration scripts: {len(narration_files)}")
            if audio_files:
                logger.info(f"🔊 Audio files: {len(audio_files)}")
            if video_files:
                logger.info(f"🎬 Rendered videos: {len(video_files)}")
            if final_videos:
                logger.info(f"🎉 Final videos (with narration): {len(final_videos)}")
            
            # Check if we have at least some scenes
            if not scene_files:
                return PipelineResult(
                    project_dir=project_dir,
                    plan=plan,
                    scene_files=[],
                    success=False,
                    error="All scenes failed to generate"
                )
            
            # Final Phase: Merge all scenes into a final video
            final_video = None
            merge_candidates = final_videos if final_videos else video_files
            if merge_candidates and self.combiner:
                try:
                    final_video = project_dir / "final_full_video.mp4"
                    self.combiner.merge_videos(
                        merge_candidates,
                        final_video
                    )
                    logger.info(f"✨ ALL SCENES MERGED: {final_video}")
                except Exception as e:
                    logger.error(f"❌ Final merging failed: {e}")

            logger.info("\n🎉 Pipeline completed successfully!")
            logger.info("=" * 60)
            
            return PipelineResult(
                project_dir=project_dir,
                plan=plan,
                scene_files=scene_files,
                success=True
            )
            
        except Exception as e:
            logger.error(f"\n❌ Pipeline failed: {e}")
            logger.error("=" * 60)
            
            return PipelineResult(
                project_dir=Path("."),
                plan=None,
                scene_files=[],
                success=False,
                error=str(e)
            )
    
    def run_parallel_v1(
        self,
        topic: str,
        duration: int = 600,
        domain: Domain = Domain.MATHEMATICS,
        render: bool = False,
        add_narration: bool = False,
        quality: str = "low"
    ) -> PipelineResult:
        """
        Run pipeline with SOLUTION 1: Per-Scene Parallelism.
        
        Strategy: Generate code + narration in parallel for EACH scene.
        Expected speedup: ~2x faster than sequential.
        
        Args: Same as run()
        Returns: PipelineResult
        """
        from backend.parallel_generation import generate_scene_parallel_v1
        
        logger.info("=" * 60)
        logger.info(f"🎬 PIPELINE: SOLUTION 1 (Per-Scene Parallelism)")
        logger.info(f"   Topic: {topic}")
        logger.info(f"   Duration: {duration}s")
        logger.info("=" * 60)
        
        try:
            # Step 1: Create project directory
            project_dir = self._create_project_dir(topic)
            
            # Step 2: Generate plan
            logger.info("\n📋 STEP 1: Planning scenes...")
            from backend.agents.schemas import PlannerInput
            planner_input = PlannerInput(
                topic=topic,
                domain=domain,
                target_duration=duration
            )
            plan = self.planner.execute(planner_input)
            logger.info(f"✅ Generated plan with {len(plan.scenes)} scenes")
            self._save_plan(plan, project_dir)
            
            # Step 3: Generate scenes with per-scene parallelism
            logger.info(f"\n🎨 STEP 2: Generating {len(plan.scenes)} scenes (PARALLEL)...")
            scene_files = []
            failed_scenes = []
            
            for i, scene in enumerate(plan.scenes, 1):
                try:
                    result = generate_scene_parallel_v1(
                        pipeline=self,
                        scene=scene,
                        scene_index=i,
                        topic=topic,
                        project_dir=project_dir,
                        add_narration=add_narration,
                        render=render,
                        quality=quality
                    )
                    scene_files.append(result['code'])
                except Exception as e:
                    logger.error(f"❌ Scene {i} failed: {e}")
                    failed_scenes.append((i, scene.title, str(e)))
            
            # Summary
            logger.info("\n" + "=" * 60)
            logger.info("📊 SOLUTION 1 SUMMARY")
            logger.info("=" * 60)
            logger.info(f"✅ Successful scenes: {len(scene_files)}/{len(plan.scenes)}")
            logger.info(f"📁 Output directory: {project_dir}")
            
            if not scene_files:
                return PipelineResult(
                    project_dir=project_dir,
                    plan=plan,
                    scene_files=[],
                    success=False,
                    error="All scenes failed to generate"
                )
            
            return PipelineResult(
                project_dir=project_dir,
                plan=plan,
                scene_files=scene_files,
                success=True
            )
            
        except Exception as e:
            logger.error(f"\n❌ Pipeline failed: {e}")
            return PipelineResult(
                project_dir=Path("."),
                plan=None,
                scene_files=[],
                success=False,
                error=str(e)
            )
    
    def run_parallel_v2(
        self,
        topic: str,
        duration: int = 600,
        domain: Domain = Domain.MATHEMATICS,
        render: bool = False,
        add_narration: bool = False,
        quality: str = "low"
    ) -> PipelineResult:
        """
        Run pipeline with SOLUTION 2: Batch Parallelism.
        
        Strategy: Generate ALL code first, then ALL narration.
        Expected speedup: ~4-6x faster than sequential.
        
        Args: Same as run()
        Returns: PipelineResult
        """
        from backend.parallel_generation import generate_all_scenes_parallel_v2
        
        logger.info("=" * 60)
        logger.info(f"🎬 PIPELINE: SOLUTION 2 (Batch Parallelism)")
        logger.info(f"   Topic: {topic}")
        logger.info(f"   Duration: {duration}s")
        logger.info("=" * 60)
        
        try:
            # Step 1: Create project directory
            project_dir = self._create_project_dir(topic)
            
            # Step 2: Generate plan
            logger.info("\n📋 STEP 1: Planning scenes...")
            from backend.agents.schemas import PlannerInput
            planner_input = PlannerInput(
                topic=topic,
                domain=domain,
                target_duration=duration
            )
            plan = self.planner.execute(planner_input)
            logger.info(f"✅ Generated plan with {len(plan.scenes)} scenes")
            self._save_plan(plan, project_dir)
            
            # Step 3: Generate all scenes with batch parallelism
            logger.info(f"\n🎨 STEP 2: Generating {len(plan.scenes)} scenes (BATCH PARALLEL)...")
            results = generate_all_scenes_parallel_v2(
                pipeline=self,
                scenes=plan.scenes,
                topic=topic,
                project_dir=project_dir,
                add_narration=add_narration,
                render=render,
                quality=quality,
                max_workers=4
            )
            
            # Summary
            logger.info("\n" + "=" * 60)
            logger.info("📊 SOLUTION 2 SUMMARY")
            logger.info("=" * 60)
            logger.info(f"✅ Code files: {len(results['code'])}")
            logger.info(f"✅ Narration files: {len(results['narration'])}")
            logger.info(f"✅ Audio files: {len(results['audio'])}")
            logger.info(f"✅ Video files: {len(results['video'])}")
            logger.info(f"✅ Final videos: {len(results['final'])}")
            logger.info(f"📁 Output directory: {project_dir}")
            
            if not results['code']:
                return PipelineResult(
                    project_dir=project_dir,
                    plan=plan,
                    scene_files=[],
                    success=False,
                    error="All scenes failed to generate"
                )
            
            # PHASE 5: Merge all scenes into a final video
            final_video = None
            if results['final'] and self.combiner:
                try:
                    final_video = project_dir / "final_full_video.mp4"
                    self.combiner.merge_videos(
                        results['final'],
                        final_video
                    )
                    logger.info(f"✨ ALL SCENES MERGED: {final_video}")
                except Exception as e:
                    logger.error(f"❌ Final merging failed: {e}")
            
            return PipelineResult(
                project_dir=project_dir,
                plan=plan,
                scene_files=results['code'],
                success=True
            )
            
        except Exception as e:
            logger.error(f"\n❌ Pipeline failed: {e}")
            return PipelineResult(
                project_dir=Path("."),
                plan=None,
                scene_files=[],
                success=False,
                error=str(e)
            )



# ============================================================
# EXAMPLE USAGE & TESTING
# ============================================================

if __name__ == "__main__":
    """
    Test the complete pipeline.
    
    RUN:
        python -m backend.pipeline
    
    WHAT IT DOES:
    - Generates complete video package for "Pythagorean Theorem"
    - Creates 6 Manim scene files
    - Saves everything to organized directory
    """
    
    print("\n" + "=" * 60)
    print("TESTING COMPLETE PIPELINE")
    print("=" * 60)
    
    # Create pipeline
    pipeline = Pipeline()
    
    # Run for Pythagorean Theorem
    result = pipeline.run(
        topic="Neural Networks",
        duration=600,
        domain=Domain.COMPUTER_SCIENCE
    )
    
    # Show results
    print("\n" + "=" * 60)
    print("RESULTS")
    print("=" * 60)
    print(result)
    
    if result.success:
        print(f"\n✅ Success! Check the output directory:")
        print(f"   {result.project_dir}")
        print(f"\n📝 To render a scene:")
        print(f"   cd {result.project_dir}")
        print(f"   manim -pql {result.scene_files[0].name} <ClassName>")
    else:
        print(f"\n❌ Pipeline failed: {result.error}")
        exit(1)
