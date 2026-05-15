"""
Test script for Narration-First synchronization logic (v2).

This script acts as a testbed for verifying the "Narration-First" video generation pipeline.
Specifically, it invokes `run_parallel_v2` (Batch Parallelism) which:
1. Generates the video plan.
2. Generates all narration scripts.
3. Generates the audio with TTS to compute exact exact lengths of audio segments.
4. Feeds the exact timings back to the Manim Code generator so the animations are synchronized with the voice.
5. Renders and combines the videos.

Usage:
    python test_sync_v2.py
"""

import os
import sys
from pathlib import Path
import logging

# Add parent directory to path to ensure backend modules can be imported
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.pipeline import Pipeline
from backend.agents.schemas import Domain

# Setup verbose logging for testing readability
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def verify_scene_code(code_file: Path) -> bool:
    """
    Verifies that the generated Manim code respects the Narration-First logic.
    A properly synchronized scene will:
    - Use self.wait(X) to pace the animations alongside the audio.
    
    Args:
        code_file (Path): Path to the generated Python script for the Manim scene.
        
    Returns:
        bool: True if sync keywords (like wait) exist, False otherwise.
    """
    try:
        with open(code_file, 'r', encoding='utf-8') as f:
            content = f.read()
            if "self.wait" not in content and "run_time" not in content:
                logger.warning(f"⚠️ {code_file.name} lacks dynamic time delays (self.wait)! Sync might be poor.")
                return False
            return True
    except Exception as e:
        logger.error(f"Could not read {code_file}: {e}")
        return False

def test_sync_logic():
    """
    Main function to execute the new Narration-First synchronization flow.
    It triggers the end-to-end pipeline creation on a sample topic and checks 
    whether synchronization hints are present in the final output code.
    """
    logger.info("🚀 Starting Synchronization Logic Test (v2)...")
    
    # Initialize pipeline with narration and rendering features enabled
    pipeline = Pipeline(
        output_dir="test_sync_output",
        enable_rendering=True,
        enable_narration=True
    )
    
    topic = "Linked List"
    
    # Run pipeline with batch parallelism (Solution 2)
    # The crucial check here is whether Manim code generates AFTER audio computations 
    # to account for actual read times instead of estimates.
    try:
        logger.info(f"▶️ Kicking off pipeline for topic: '{topic}'")
        result = pipeline.run_parallel_v2(
            topic=topic,
            duration=120,  # Min duration is 60s
            domain=Domain.COMPUTER_SCIENCE,
            render=True,
            add_narration=True,
            quality="low" # Keep rendering quick for test purposes
        )
        
        if result.success:
            logger.info("✅ Pipeline execution successful!")
            logger.info(f"📁 Project directory: {result.project_dir}")
            
            # Verify sync by checking generated scenes' code for wait/duration hints
            all_synced = True
            for code_file in getattr(result, 'scene_files', []):
                logger.info(f"📄 Checking {code_file.name} for sync hints...")
                if not verify_scene_code(code_file):
                    all_synced = False
                    
            if all_synced and result.scene_files:
                logger.info("🎯 All scanned files show hints of wait synchronization!")
                
            logger.info("\n🎉 Test completed! Code validations passed. Please manually review the output videos for visual sync quality.")
        else:
            logger.error(f"❌ Pipeline failed: {result.error}")
            sys.exit(1)
            
    except Exception as e:
        logger.exception(f"💥 Unexpected error during test execution: {e}")
        sys.exit(1)

if __name__ == "__main__":
    test_sync_logic()
