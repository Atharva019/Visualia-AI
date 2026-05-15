"""
Renderer Module - Executes Manim to Generate Videos

WHY THIS MODULE:
- Automates Manim rendering process
- Handles errors gracefully
- Captures output for debugging
- Provides clean API for pipeline

WHAT IT DOES:
Input: Python file path + class name
Output: MP4 video file path

HOW IT WORKS:
1. Validate input file exists
2. Run manim command via subprocess
3. Capture output and errors
4. Return video path or raise exception

USAGE:
    from backend.renderer import Renderer
    
    renderer = Renderer()
    video_path = renderer.render_scene(
        "scene_01.py",
        "WhatIsARightTriangle",
        quality="low"
    )
"""

import logging
import subprocess
from pathlib import Path
from typing import Optional, Tuple, Dict
import re

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RenderError(Exception):
    """Raised when rendering fails."""
    pass


class Renderer:
    """
    Handles Manim rendering of scene files.
    
    QUALITY LEVELS:
    - low: 480p15 (fast, for testing)
    - medium: 720p30 (balanced)
    - high: 1080p60 (production quality)
    
    FLAGS:
    - -p: Preview after rendering (opens video)
    - -q: Quality level (l=low, m=medium, h=high)
    - --disable_caching: Don't cache (slower but safer)
    """
    
    QUALITY_FLAGS = {
        "low": "-ql",
        "medium": "-qm",
        "high": "-qh"
    }
    
    def __init__(self, preview: bool = False):
        """
        Initialize renderer.
        
        Args:
            preview: If True, open video after rendering
        
        WHY PREVIEW OPTIONAL:
        - Useful for testing (see results immediately)
        - Annoying in batch processing (opens 6 videos!)
        """
        self.preview = preview
    
    def _extract_class_name(self, filepath: Path) -> Optional[str]:
        """
        Extract class name from Python file.
        
        Args:
            filepath: Path to .py file
        
        Returns:
            Class name or None if not found
        
        WHY:
        - Manim needs class name to render
        - Auto-detect instead of requiring user input
        - Fallback if detection fails
        """
        try:
            with open(filepath, 'r') as f:
                content = f.read()
            
            # Find class definition: class ClassName(Scene):
            match = re.search(r'class\s+(\w+)\s*\(\s*Scene\s*\)', content)
            if match:
                return match.group(1)
            
            return None
        except Exception as e:
            logger.warning(f"Could not extract class name: {e}")
            return None
    
    def parse_rendering_error(self, stderr: str, stdout: str) -> Dict[str, str]:
        """
        Parse Manim rendering error to extract useful information.
        
        Args:
            stderr: Standard error output from Manim
            stdout: Standard output from Manim
        
        Returns:
            Dict with error details: {
                'type': 'syntax' | 'runtime' | 'import' | 'unknown',
                'message': 'Error description',
                'line': Line number if available,
                'suggestion': Helpful suggestion
            }
        
        WHY:
        - Manim errors can be cryptic
        - Extract actionable information
        - Provide helpful suggestions
        """
        error_info = {
            'type': 'unknown',
            'message': '',
            'line': None,
            'suggestion': ''
        }
        
        # Combine stderr and stdout for analysis
        full_output = stderr + "\n" + stdout
        
        # Pattern 1: Python syntax errors
        syntax_match = re.search(r'File "([^"]+)", line (\d+).*?\n.*?\n\s*(.*?)\n.*?(SyntaxError|IndentationError): (.+)', full_output, re.DOTALL)
        if syntax_match:
            error_info['type'] = 'syntax'
            error_info['line'] = syntax_match.group(2)
            error_info['message'] = f"{syntax_match.group(4)}: {syntax_match.group(5)}"
            error_info['suggestion'] = "Check Python syntax. Common issues: missing colons, unmatched parentheses, incorrect indentation."
            return error_info
        
        # Pattern 2: Import errors
        import_match = re.search(r'(ImportError|ModuleNotFoundError): (.+)', full_output)
        if import_match:
            error_info['type'] = 'import'
            error_info['message'] = import_match.group(2)
            error_info['suggestion'] = "Check that all required modules are imported. Manim objects must be imported from 'manim'."
            return error_info
        
        # Pattern 3: AttributeError (often from deprecated methods)
        attr_match = re.search(r"AttributeError: '(\w+)' object has no attribute '(\w+)'", full_output)
        if attr_match:
            error_info['type'] = 'runtime'
            error_info['message'] = f"{attr_match.group(1)} has no attribute '{attr_match.group(2)}'"
            error_info['suggestion'] = f"The attribute '{attr_match.group(2)}' may be deprecated or misspelled. Check Manim documentation for {attr_match.group(1)}."
            return error_info
        
        # Pattern 4: NameError (undefined variable)
        name_match = re.search(r"NameError: name '(\w+)' is not defined", full_output)
        if name_match:
            error_info['type'] = 'runtime'
            error_info['message'] = f"Name '{name_match.group(1)}' is not defined"
            error_info['suggestion'] = f"Variable or function '{name_match.group(1)}' is not defined. Check spelling and imports."
            return error_info
        
        # Pattern 5: TypeError
        type_match = re.search(r'TypeError: (.+)', full_output)
        if type_match:
            error_info['type'] = 'runtime'
            error_info['message'] = type_match.group(1)
            error_info['suggestion'] = "Check function arguments and their types."
            return error_info
        
        # Generic error extraction - Look for the actual error message, usually at the bottom
        # Skip lines like "except Exception:" or "raise Exception" which are part of tracebacks
        boilerplate_patterns = [r'except\s+Exception', r'raise\s+\w+', r'try:', r'while True:']
        
        candidates = []
        for line in full_output.split('\n'):
            line_lower = line.lower()
            if 'error' in line_lower or 'exception' in line_lower:
                # If it matches boilerplate, skip it
                if any(re.search(p, line) for p in boilerplate_patterns):
                    continue
                candidates.append(line.strip())
        
        if candidates:
            # Usually the last one is the most specific error message in a traceback
            error_info['message'] = candidates[-1][:200]
            error_info['suggestion'] = "Review the full error output for more details."
        else:
            error_info['message'] = "Unknown rendering error"
            error_info['suggestion'] = "Check Manim output logs for details."
        
        return error_info
    
    def render_scene(
        self,
        filepath: Path,
        class_name: Optional[str] = None,
        quality: str = "low",
        output_dir: Optional[Path] = None
    ) -> Path:
        """
        Render a Manim scene to video.
        
        Args:
            filepath: Path to .py file containing scene
            class_name: Name of Scene class (auto-detected if None)
            quality: "low", "medium", or "high"
            output_dir: Where to save video (default: media/videos/)
        
        Returns:
            Path: Path to rendered video file
        
        Raises:
            RenderError: If rendering fails
        
        PROCESS:
        1. Validate file exists
        2. Extract/validate class name
        3. Build manim command
        4. Execute subprocess
        5. Find output video
        6. Return path
        """
        logger.info(f"🎬 Rendering: {filepath.name}")
        
        # Validate file exists
        if not filepath.exists():
            raise RenderError(f"File not found: {filepath}")
        
        # Get class name
        if class_name is None:
            class_name = self._extract_class_name(filepath)
            if class_name is None:
                raise RenderError(f"Could not find Scene class in {filepath}")
        
        logger.info(f"   Class: {class_name}")
        logger.info(f"   Quality: {quality}")
        
        # Build command
        quality_flag = self.QUALITY_FLAGS.get(quality, "-ql")
        
        # Convert to absolute path to handle spaces in directory names
        filepath = filepath.resolve()
        
        cmd = ["manim"]
        
        # Add preview flag if requested
        if self.preview:
            cmd.append("-p")
        
        # Add quality flag
        cmd.append(quality_flag)
        
        # Add output directory if specified
        if output_dir:
            cmd.extend(["--media_dir", str(output_dir)])
        
        # CRITICAL FIX: Use absolute path string to handle spaces properly
        # subprocess.run() handles spaces in arguments correctly when passed as list
        filepath_str = str(filepath)
        cmd.extend([filepath_str, class_name])
        
        logger.info(f"   Command: {' '.join(cmd)}")
        
        try:
            # CRITICAL FIX: Don't set cwd when path contains spaces
            # Let manim handle the absolute path directly
            # subprocess.run() with list arguments properly escapes spaces
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
                # REMOVED: cwd parameter - causes issues with spaces in paths
            )
            
            # Check for errors
            if result.returncode != 0:
                logger.error(f"❌ Rendering failed!")
                
                # Parse error for better diagnostics
                error_info = self.parse_rendering_error(result.stderr, result.stdout)
                
                logger.error(f"Error Type: {error_info['type']}")
                logger.error(f"Message: {error_info['message']}")
                if error_info['line']:
                    logger.error(f"Line: {error_info['line']}")
                logger.error(f"Suggestion: {error_info['suggestion']}")
                
                # Show full output for debugging
                if result.stderr:
                    logger.error(f"\nFull STDERR:\n{result.stderr[:500]}...")
                
                raise RenderError(
                    f"Manim rendering failed ({error_info['type']}): {error_info['message']}. "
                    f"Suggestion: {error_info['suggestion']}"
                )
            
            # Find output video
            video_path = self._find_output_video(filepath, class_name, quality)
            
            if video_path and video_path.exists():
                logger.info(f"✅ Rendered: {video_path}")
                return video_path
            else:
                raise RenderError(f"Video file not found after rendering")
        
        except subprocess.TimeoutExpired:
            raise RenderError("Rendering timed out (>5 minutes)")
        except Exception as e:
            raise RenderError(f"Rendering failed: {e}")
    
    def _find_output_video(
        self,
        source_file: Path,
        class_name: str,
        quality: str
    ) -> Optional[Path]:
        """
        Find the rendered video file.
        
        Args:
            source_file: Original .py file
            class_name: Scene class name
            quality: Quality level
        
        Returns:
            Path to video or None
        
        WHY COMPLEX:
        - Manim creates nested directory structure
        - media/videos/filename/quality/classname.mp4
        - Need to search for it
        """
        # Manim output structure:
        # media/videos/{filename}/{quality}/{classname}.mp4
        
        quality_dirs = {
            "low": "480p15",
            "medium": "720p30",
            "high": "1080p60"
        }
        
        quality_dir = quality_dirs.get(quality, "480p15")
        
        # Try relative to source file
        media_dir = source_file.parent / "media" / "videos"
        
        if not media_dir.exists():
            # Try absolute media directory
            media_dir = Path("media") / "videos"
        
        # Look for video file
        filename_base = source_file.stem  # filename without .py
        
        possible_paths = [
            media_dir / filename_base / quality_dir / f"{class_name}.mp4",
            media_dir / quality_dir / f"{class_name}.mp4",
        ]
        
        for path in possible_paths:
            if path.exists():
                return path
        
        # Search recursively as fallback
        if media_dir.exists():
            for video in media_dir.rglob(f"{class_name}.mp4"):
                return video
        
        return None
    
    def render_multiple(
        self,
        scene_files: list[Path],
        quality: str = "low",
        continue_on_error: bool = True
    ) -> dict[Path, Path]:
        """
        Render multiple scenes.
        
        Args:
            scene_files: List of .py files to render
            quality: Quality level
            continue_on_error: If True, continue after failures
        
        Returns:
            Dict mapping source file → video file
        
        WHY:
        - Batch processing
        - Progress tracking
        - Graceful error handling
        """
        results = {}
        failed = []
        
        logger.info(f"🎬 Rendering {len(scene_files)} scenes...")
        
        for i, filepath in enumerate(scene_files, 1):
            logger.info(f"\n--- Scene {i}/{len(scene_files)} ---")
            
            try:
                video_path = self.render_scene(filepath, quality=quality)
                results[filepath] = video_path
            except RenderError as e:
                logger.error(f"❌ Failed: {e}")
                failed.append((filepath, str(e)))
                
                if not continue_on_error:
                    raise
        
        # Summary
        logger.info(f"\n{'='*60}")
        logger.info(f"✅ Rendered: {len(results)}/{len(scene_files)}")
        
        if failed:
            logger.warning(f"❌ Failed: {len(failed)}")
            for filepath, error in failed:
                logger.warning(f"   - {filepath.name}: {error}")
        
        return results


# ============================================================
# EXAMPLE USAGE & TESTING
# ============================================================

if __name__ == "__main__":
    """
    Test the renderer.
    
    RUN:
        python -m backend.renderer
    """
    
    print("\n" + "="*60)
    print("TESTING RENDERER")
    print("="*60)
    
    # Create renderer
    renderer = Renderer(preview=False)
    
    # Test with simple scene
    test_file = Path("output/neural_networks_20260207_195815/scene_01_WhatAreNeuralNetworks.py")
    
    if test_file.exists():
        try:
            video = renderer.render_scene(
                test_file,
                class_name="WhatAreNeuralNetworks",
                quality="low"
            )
            print(f"\n✅ Success! Video: {video}")
        except RenderError as e:
            print(f"\n❌ Failed: {e}")
    else:
        print(f"\n⚠️  Test file not found: {test_file}")
        print("Create a test scene first!")