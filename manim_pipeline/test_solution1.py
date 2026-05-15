#!/usr/bin/env python3
"""
Test Script: Solution 1 - Per-Scene Parallelism

This script tests the per-scene parallel generation approach where
code and narration are generated in parallel for each scene.

Usage:
    python test_solution1.py
"""

import sys
import time
from pathlib import Path
from datetime import datetime

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from backend.pipeline import Pipeline
from backend.agents.schemas import Domain

def main():
    print("=" * 70)
    print("TESTING SOLUTION 1: PER-SCENE PARALLELISM")
    print("=" * 70)
    print("\nStrategy: Generate code + narration in parallel for EACH scene")
    print("Expected speedup: ~2x faster than sequential\n")
    
    # Configuration
    topic = "Introduction to Sorting Algorithms"
    duration = 180  # 3 minutes = ~3 scenes
    domain = Domain.COMPUTER_SCIENCE
    
    # Create pipeline with all features enabled
    print("🔧 Initializing pipeline with rendering and narration...")
    pipeline = Pipeline(
        output_dir="output_solution1",
        enable_rendering=True,
        enable_narration=True
    )
    
    # Start timer
    start_time = time.time()
    
    # Run pipeline
    print(f"\n🎬 Starting pipeline for: {topic}")
    print(f"   Duration: {duration}s")
    print(f"   Domain: {domain.value}")
    print(f"   Start time: {datetime.now().strftime('%H:%M:%S')}\n")
    
    result = pipeline.run_parallel_v1(
        topic=topic,
        duration=duration,
        domain=domain,
        render=True,
        add_narration=True,
        quality="low"  # Use low quality for faster testing
    )
    
    # End timer
    end_time = time.time()
    elapsed_time = end_time - start_time
    
    # Results
    print("\n" + "=" * 70)
    print("SOLUTION 1 RESULTS")
    print("=" * 70)
    
    if result.success:
        print(f"✅ Status: SUCCESS")
        print(f"⏱️  Total Time: {elapsed_time:.2f} seconds ({elapsed_time/60:.2f} minutes)")
        print(f"📁 Output Directory: {result.project_dir}")
        print(f"🎬 Scenes Generated: {len(result.scene_files)}")
        
        # Count output files
        narration_files = list(result.project_dir.glob("*_narration.txt"))
        audio_files = list(result.project_dir.glob("*_audio.mp3"))
        video_files = list(result.project_dir.glob("*.mp4"))
        final_videos = list(result.project_dir.glob("*_final.mp4"))
        
        print(f"\n📊 Generated Files:")
        print(f"   - Code files: {len(result.scene_files)}")
        print(f"   - Narration scripts: {len(narration_files)}")
        print(f"   - Audio files: {len(audio_files)}")
        print(f"   - Video files: {len(video_files)}")
        print(f"   - Final videos (with audio): {len(final_videos)}")
        
        print(f"\n⚡ Performance:")
        print(f"   - Time per scene: {elapsed_time / len(result.scene_files):.2f}s")
        print(f"   - Strategy: Per-scene parallelism (code + narration)")
        
        # Save timing info
        timing_file = result.project_dir / "TIMING_SOLUTION1.txt"
        with open(timing_file, "w") as f:
            f.write(f"Solution 1: Per-Scene Parallelism\n")
            f.write(f"================================\n\n")
            f.write(f"Topic: {topic}\n")
            f.write(f"Scenes: {len(result.scene_files)}\n")
            f.write(f"Total Time: {elapsed_time:.2f} seconds\n")
            f.write(f"Time per Scene: {elapsed_time / len(result.scene_files):.2f}s\n")
            f.write(f"Start: {datetime.fromtimestamp(start_time).strftime('%H:%M:%S')}\n")
            f.write(f"End: {datetime.fromtimestamp(end_time).strftime('%H:%M:%S')}\n")
        
        print(f"\n💾 Timing saved to: {timing_file}")
        
    else:
        print(f"❌ Status: FAILED")
        print(f"⏱️  Time before failure: {elapsed_time:.2f} seconds")
        print(f"❌ Error: {result.error}")
        return 1
    
    print("\n" + "=" * 70)
    print("✅ Test completed successfully!")
    print("=" * 70)
    return 0

if __name__ == "__main__":
    sys.exit(main())
