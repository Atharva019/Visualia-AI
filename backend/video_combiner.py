"""
Video Combiner - Merges Audio and Video

WHY THIS MODULE:
- Combines rendered video + narration audio
- Creates final video with voice-over
- Handles audio/video synchronization
- Uses ffmpeg for processing

WHAT IT DOES:
Input: Video file + Audio file
Output: Combined video with audio

HOW IT WORKS:
1. Take video and audio files
2. Use ffmpeg to merge them
3. Handle duration mismatches
4. Output final video

USAGE:
    from backend.video_combiner import VideoCombiner
    
    combiner = VideoCombiner()
    final_video = combiner.combine(
        video_path="scene.mp4",
        audio_path="narration.mp3",
        output_path="scene_final.mp4"
    )
"""

import logging
import subprocess
from pathlib import Path
from typing import Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CombinerError(Exception):
    """Raised when video combining fails."""
    pass


class VideoCombiner:
    """
    Combines video and audio files using ffmpeg.
    
    FEATURES:
    - Merge video + audio
    - Handle duration mismatches
    - Preserve video quality
    - Batch processing support
    
    REQUIREMENTS:
    - ffmpeg must be installed
    """
    
    def __init__(self):
        """Initialize video combiner."""
        self._check_ffmpeg()
        self.encoder = self._get_available_h264_encoder()
        logger.info(f"🎬 Video Combiner initialized (Encoder: {self.encoder})")
    
    def _check_ffmpeg(self):
        """
        Check if ffmpeg is installed.
        
        Raises:
            CombinerError: If ffmpeg not found
        
        WHY:
        - Fail early if dependency missing
        - Clear error message
        - Better than cryptic subprocess errors
        """
        try:
            result = subprocess.run(
                ["ffmpeg", "-version"],
                capture_output=True,
                timeout=5
            )
            if result.returncode != 0:
                raise CombinerError("ffmpeg check failed")
        except FileNotFoundError:
            raise CombinerError(
                "ffmpeg not installed. Install with: sudo dnf install ffmpeg"
            )
        except Exception as e:
            raise CombinerError(f"ffmpeg check failed: {e}")
    
    def combine(
        self,
        video_path: Path,
        audio_path: Path,
        output_path: Path,
        strategy: str = "shortest",
        target_duration: Optional[float] = None
    ) -> Path:
        """
        Combine video and audio files.
        
        Args:
            video_path: Path to video file
            audio_path: Path to audio file
            output_path: Where to save combined video
            strategy: How to handle duration mismatch
                - "shortest": Match shortest duration
                - "video": Match video duration (loop/cut audio)
                - "audio": Match audio duration (freeze last frame)
            target_duration: Optional required duration (for "audio" strategy)
        """
        logger.info(f"🎬 Combining video + audio...")
        logger.info(f"   Video: {video_path.name}")
        logger.info(f"   Audio: {audio_path.name}")
        logger.info(f"   Strategy: {strategy}")
        if target_duration:
            logger.info(f"   Target Duration: {target_duration}s")
        
        # Validate inputs
        if not video_path.exists():
            raise CombinerError(f"Video not found: {video_path}")
        if not audio_path.exists():
            raise CombinerError(f"Audio not found: {audio_path}")
        
        # Create output directory
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            # Build ffmpeg command
            cmd = self._build_command(
                video_path,
                audio_path,
                output_path,
                strategy,
                target_duration
            )
            
            logger.info(f"   Command: {' '.join(cmd[:5])}...")
            
            # Run ffmpeg
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode != 0:
                logger.error(f"❌ ffmpeg failed (Code {result.returncode})")
                logger.error(f"Command: {' '.join(cmd)}")
                logger.error(f"STDERR: {result.stderr}")
                logger.error(f"STDOUT: {result.stdout}")
                raise CombinerError(f"ffmpeg failed with code {result.returncode}")
            
            if not output_path.exists():
                raise CombinerError("Output file not created")
            
            logger.info(f"✅ Combined video: {output_path}")
            return output_path
        
        except subprocess.TimeoutExpired:
            raise CombinerError("Combining timed out (>5 minutes)")
        except Exception as e:
            raise CombinerError(f"Combining failed: {e}")
    
    def _get_available_h264_encoder(self) -> str:
        """
        Detect the best available H264 encoder.
        
        FFmpeg might not have libx264 in some environments.
        This checks for alternatives in preferred order.
        """
        preferred = ["libx264", "libopenh264", "h264_nvenc", "h264_vaapi", "mpeg4"]
        
        try:
            result = subprocess.run(
                ["ffmpeg", "-encoders"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                encoders_list = result.stdout
                for enc in preferred:
                    if enc in encoders_list:
                        return enc
        except Exception as e:
            logger.warning(f"Could not detect encoders: {e}")
            
        return "libx264" # Default fallback
        
    def _build_command(
        self,
        video_path: Path,
        audio_path: Path,
        output_path: Path,
        strategy: str,
        target_duration: Optional[float] = None
    ) -> list[str]:
        """Build ffmpeg command with support for freezing last frame."""
        # Detect actual video duration to see if we need to pad
        video_duration = self._get_duration(video_path)
        
        cmd = [
            "ffmpeg",
            "-i", str(video_path),  # Input video
            "-i", str(audio_path),  # Input audio
        ]
        
        filter_complex = []
        
        # Add strategy-specific flags
        if strategy == "shortest":
            cmd.extend([
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "192k",
                "-shortest"
            ])
        elif strategy == "video":
            # Loop audio to match video
            cmd.extend([
                "-stream_loop", "-1",
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "192k",
                "-shortest"
            ])
        elif strategy == "audio":
            # Goal: Pad/Freeze last frame if video is shorter than audio
            if target_duration and video_duration and video_duration < target_duration:
                # Calculate padding required
                pad_sec = target_duration - video_duration + 0.5 # Add small buffer
                logger.info(f"   ❄️  Freezing last frame for {pad_sec:.2f}s to match audio")
                # Use tpad filter: clone (freeze) last frame
                # Note: This requires re-encoding video
                cmd.extend([
                    "-filter_complex", f"[0:v]tpad=stop_mode=clone:stop_duration={pad_sec}[v]",
                    "-map", "[v]",
                    "-map", "1:a",
                    "-c:v", self.encoder, # Use auto-detected encoder
                    "-preset", "ultrafast",
                    "-crf", "23",
                    "-c:a", "aac",
                    "-b:a", "192k"
                    # -shortest removed to prioritize audio duration
                ])
            else:
                # If already long enough or no duration info, just combine
                cmd.extend([
                    "-c:v", "copy",
                    "-c:a", "aac",
                    "-b:a", "192k",
                    "-shortest"
                ])
        else:
            # Default fallback
            cmd.extend(["-c:v", "copy", "-c:a", "aac", "-shortest"])

        cmd.extend([
            "-y",
            str(output_path)
        ])
        
        return cmd

    def _get_duration(self, path: Path) -> Optional[float]:
        """Get duration of a media file using ffprobe."""
        try:
            cmd = [
                "ffprobe", "-v", "error", 
                "-show_entries", "format=duration", 
                "-of", "default=noprint_wrappers=1:nokey=1", 
                str(path)
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                return float(result.stdout.strip())
        except Exception:
            pass
        return None
        
    def merge_videos(
        self,
        video_paths: list[Path],
        output_path: Path
    ) -> Path:
        """
        Merge multiple MP4 files into a single video using concat demuxer.
        
        WHY:
        - Combine educational scenes into full video
        - Efficient merging without full re-encoding
        - Preserves quality
        """
        self._check_ffmpeg()
        
        if not video_paths:
            raise CombinerError("No video paths provided for merging")
            
        logger.info(f"🎞️  Merging {len(video_paths)} videos into: {output_path.name}")
        
        # Create concat list file
        list_file = output_path.parent / "concat_list.txt"
        try:
            with open(list_file, "w") as f:
                for path in video_paths:
                    if not path.exists():
                        continue
                    # FFmpeg requires escaping for single quotes and relative paths
                    # Using absolute path with safe=0
                    f.write(f"file '{path.absolute()}'\n")
            
            # Build command
            # -f concat: use concat demuxer
            # -safe 0: allow absolute paths
            # -c copy: copy streams without re-encoding
            cmd = [
                "ffmpeg", "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", str(list_file),
                "-c", "copy",
                str(output_path)
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                logger.error("❌ FFmpeg merge failed!")
                logger.error(f"Command: {' '.join(cmd)}")
                logger.error(f"STDERR: {result.stderr}")
                logger.error(f"STDOUT: {result.stdout}")
                raise CombinerError(f"Merge failed: {result.stderr}")
                
            logger.info(f"✅ Full video created: {output_path.name}")
            return output_path
            
        except Exception as e:
            logger.error(f"❌ Exception during merge: {e}")
            raise CombinerError(f"Merge failed due to exception: {e}")
        finally:
            # Cleanup
            if list_file.exists():
                logger.info(f"🧹 Cleaning up concat list: {list_file.name}")
                list_file.unlink()
    
    def combine_batch(
        self,
        pairs: list[tuple[Path, Path, Path]],
        strategy: str = "shortest"
    ) -> dict[Path, Path]:
        """
        Combine multiple video+audio pairs.
        
        Args:
            pairs: List of (video, audio, output) tuples
            strategy: Duration strategy
        
        Returns:
            Dict mapping output path → success/failure
        
        WHY:
        - Batch processing
        - Progress tracking
        - Continue on error
        """
        results = {}
        failed = []
        
        logger.info(f"🎬 Combining {len(pairs)} video+audio pairs...")
        
        for i, (video, audio, output) in enumerate(pairs, 1):
            logger.info(f"\n--- Pair {i}/{len(pairs)} ---")
            
            try:
                result = self.combine(video, audio, output, strategy)
                results[output] = result
            except CombinerError as e:
                logger.error(f"❌ Failed: {e}")
                failed.append((output, str(e)))
        
        logger.info(f"\n✅ Combined: {len(results)}/{len(pairs)}")
        if failed:
            logger.warning(f"❌ Failed: {len(failed)}")
        
        return results


# ============================================================
# EXAMPLE USAGE & TESTING
# ============================================================

if __name__ == "__main__":
    """
    Test the video combiner.
    
    RUN:
        python -m backend.video_combiner
    
    NOTE: Requires existing video and audio files
    """
    
    print("\n" + "="*60)
    print("TESTING VIDEO COMBINER")
    print("="*60)
    
    try:
        combiner = VideoCombiner()
        print("\n✅ ffmpeg is installed and working!")
        
        # Check for test files
        test_video = Path("media/videos/test_manim/480p15/HelloManim.mp4")
        test_audio = Path("test_narration.mp3")
        
        if test_video.exists() and test_audio.exists():
            print(f"\n📹 Found test files:")
            print(f"   Video: {test_video}")
            print(f"   Audio: {test_audio}")
            
            output = Path("test_combined.mp4")
            
            result = combiner.combine(
                test_video,
                test_audio,
                output,
                strategy="shortest"
            )
            
            print(f"\n✅ Success! Combined video: {result}")
        else:
            print(f"\n⚠️  Test files not found")
            print(f"   Create video and audio files first")
    
    except CombinerError as e:
        print(f"\n❌ Failed: {e}")
