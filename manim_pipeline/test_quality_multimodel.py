"""
Comprehensive Test Script for Content Quality Improvements
Tests multi-model approach and tracks timing/quality metrics
"""

import time
import json
from pathlib import Path
from datetime import datetime
from backend.pipeline import Pipeline
from backend.config import get_settings

# Test configuration
TEST_TOPICS = [
    "Bubble Sort Algorithm",
    "Introduction to Neural Networks"
]

def run_quality_test():
    """Run comprehensive quality test with timing and metrics."""
    
    print("=" * 80)
    print("CONTENT QUALITY IMPROVEMENT TEST")
    print("=" * 80)
    
    # Get settings
    settings = get_settings()
    
    print(f"\n🤖 Multi-Model Configuration:")
    print(f"  Planner Model: {settings.ollama_model_planner}")
    print(f"  Manim Code Model: {settings.ollama_model_manim_code}")
    print(f"  Narration Model: {settings.ollama_model_narration}")
    
    # Initialize pipeline with multi-model support
    pipeline = Pipeline()
    
    # Override Manim Code Agent with specialized model
    from backend.services.llm import LLMService
    from backend.agents.manim_code import ManimCodeAgent
    
    # Create specialized LLM service for Manim code
    manim_llm = LLMService(model=settings.ollama_model_manim_code)
    pipeline.manim_code_agent = ManimCodeAgent(
        llm_service=manim_llm,
        model_override=settings.ollama_model_manim_code
    )
    
    print(f"\n✅ Pipeline initialized with multi-model support")
    
    # Results tracking
    results = {
        "test_date": datetime.now().isoformat(),
        "models": {
            "planner": settings.ollama_model_planner,
            "manim_code": settings.ollama_model_manim_code,
            "narration": settings.ollama_model_narration
        },
        "tests": []
    }
    
    # Run tests for each topic
    for topic in TEST_TOPICS:
        print(f"\n{'=' * 80}")
        print(f"Testing Topic: {topic}")
        print(f"{'=' * 80}")
        
        test_start = time.time()
        
        try:
            # Run pipeline
            result = pipeline.run_parallel_v2(
                topic=topic,
                duration=180,  # 3 minutes
                render=True,
                add_narration=True,
                quality="low"
            )
            
            test_duration = time.time() - test_start
            
            # Analyze results
            # Note: run_parallel_v2 returns PipelineResult with scene_files
            test_result = {
                "topic": topic,
                "success": result.success,
                "total_duration": round(test_duration, 2),
                "scenes_generated": len(result.scene_files),
                "scenes_rendered": sum(1 for s in result.scene_files if s.exists()), # Check if files produced
                "errors": result.error,
                "output_dir": str(result.project_dir)
            }
            
            # Analyze generated code quality
            code_quality = analyze_code_quality(result.project_dir)
            test_result["code_quality"] = code_quality
            
            results["tests"].append(test_result)
            
            print(f"\n✅ Test completed in {test_duration:.2f}s")
            print(f"   Scenes: {test_result['scenes_generated']}")
            print(f"   Rendered: {test_result['scenes_rendered']}")
            print(f"   Success Rate: {test_result['scenes_rendered']}/{test_result['scenes_generated']}")
            
        except Exception as e:
            test_duration = time.time() - test_start
            print(f"\n❌ Test failed after {test_duration:.2f}s: {e}")
            
            results["tests"].append({
                "topic": topic,
                "success": False,
                "total_duration": round(test_duration, 2),
                "error": str(e)
            })
    
    # Save results
    results_file = Path("test_results_quality_improvements.json")
    with open(results_file, "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"\n{'=' * 80}")
    print("TEST SUMMARY")
    print(f"{'=' * 80}")
    print(f"\n📊 Results saved to: {results_file}")
    
    # Print summary
    total_tests = len(results["tests"])
    successful_tests = sum(1 for t in results["tests"] if t.get("success", False))
    total_duration = sum(t["total_duration"] for t in results["tests"])
    
    print(f"\n✅ Successful: {successful_tests}/{total_tests}")
    print(f"⏱️  Total Time: {total_duration:.2f}s")
    print(f"📈 Average Time: {total_duration/total_tests:.2f}s per topic")
    
    # Print code quality metrics
    print(f"\n📝 Code Quality Metrics:")
    for test in results["tests"]:
        if "code_quality" in test:
            print(f"\n  {test['topic']}:")
            cq = test["code_quality"]
            print(f"    Text Overflow Issues: {cq['text_overflow_count']}")
            print(f"    MathTex Misuse: {cq['mathtex_misuse_count']}")
            print(f"    Visual Demonstrations: {cq['has_visual_demo']}")
            print(f"    Average Text Length: {cq['avg_text_length']:.1f} chars")
    
    return results

def analyze_code_quality(output_dir: Path) -> dict:
    """Analyze generated code for quality metrics."""
    
    quality_metrics = {
        "text_overflow_count": 0,
        "mathtex_misuse_count": 0,
        "has_visual_demo": False,
        "avg_text_length": 0,
        "total_scenes": 0
    }
    
    if not output_dir or not output_dir.exists():
        return quality_metrics
    
    # Find all .py scene files
    scene_files = list(output_dir.glob("scene_*.py"))
    quality_metrics["total_scenes"] = len(scene_files)
    
    text_lengths = []
    
    for scene_file in scene_files:
        try:
            with open(scene_file, 'r') as f:
                code = f.read()
            
            # Check for text overflow (Text objects with >60 chars)
            import re
            text_matches = re.findall(r'Text\(["\']([^"\']+)["\']\s*(?:,\s*font_size=(\d+))?\)', code)
            for text_content, font_size in text_matches:
                text_lengths.append(len(text_content))
                if len(text_content) > 60:
                    quality_metrics["text_overflow_count"] += 1
            
            # Check for MathTex misuse (non-math content)
            mathtex_matches = re.findall(r'MathTex\(r?["\']([^"\']+)["\']\)', code)
            for content in mathtex_matches:
                # Check if it's actually math
                math_symbols = ['^', '_', '\\\\', 'frac', 'sqrt', 'sum', 'int', '=']
                has_math = any(sym in content for sym in math_symbols)
                if not has_math and len(content) > 20:
                    quality_metrics["mathtex_misuse_count"] += 1
            
            # Check for visual demonstrations (not just text)
            visual_indicators = ['Circle', 'Square', 'Rectangle', 'VGroup', 'Line', 'Arrow', 'Dot']
            if any(indicator in code for indicator in visual_indicators):
                quality_metrics["has_visual_demo"] = True
                
        except Exception as e:
            print(f"Warning: Could not analyze {scene_file}: {e}")
    
    if text_lengths:
        quality_metrics["avg_text_length"] = sum(text_lengths) / len(text_lengths)
    
    return quality_metrics

if __name__ == "__main__":
    results = run_quality_test()
    
    print(f"\n{'=' * 80}")
    print("✅ Quality test completed!")
    print(f"{'=' * 80}\n")
