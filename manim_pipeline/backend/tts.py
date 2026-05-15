"""
TTS Service - Text-to-Speech Conversion

WHY THIS MODULE:
- Converts narration scripts → audio files
- Uses Google Text-to-Speech (gTTS)
- Handles audio processing
- Manages file output

WHAT IT DOES:
Input: Text string
Output: MP3 audio file

HOW IT WORKS:
1. Take narration text
2. Convert to speech using gTTS
3. Save as MP3 file
4. Optionally adjust speed
5. Return audio file path

USAGE:
    from backend.tts import TTSService
    
    tts = TTSService()
    audio_path = tts.generate_audio(
        "Hello, this is a narration",
        output_path="narration.mp3"
    )
"""

import logging
from pathlib import Path
from typing import Optional
import subprocess
import asyncio
from enum import Enum

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TTSBackend(Enum):
    """Available TTS backends."""
    GTTS = "gtts"
    EDGE_TTS = "edge-tts"


class TTSError(Exception):
    """Raised when TTS generation fails."""
    pass


class TTSService:
    """
    Text-to-Speech service using Google TTS.
    
    FEATURES:
    - Natural-sounding voice
    - Multiple languages support
    - Speed adjustment
    - Free to use
    
    LIMITATIONS:
    - Requires internet connection
    - Google's voice (can't customize much)
    - Rate limits (but generous)
    """
    
    def __init__(
        self,
        language: str = "en",
        slow: bool = False,
        backend: str = "edge-tts",
        speech_rate: float = 1.2
    ):
        """
        Initialize TTS service.
        
        Args:
            language: Language code (en, es, fr, etc.)
            slow: If True, speak slowly (gTTS only)
            backend: TTS backend to use ("gtts" or "edge-tts")
            speech_rate: Speech rate multiplier (1.0 = normal, 1.3 = 30% faster)
        
        WHY CONFIGURABLE:
        - Support multiple TTS engines
        - Adjust speed for better pacing
        - Balance quality vs speed
        """
        self.language = language
        self.slow = slow
        self.backend = backend
        self.speech_rate = speech_rate
        
        # Edge TTS voice mapping
        self.edge_voices = {
            "en": "en-US-AriaNeural",  # Female, natural
            "en-male": "en-US-GuyNeural",  # Male, natural
            "es": "es-ES-ElviraNeural",
            "fr": "fr-FR-DeniseNeural",
        }
        
        logger.info(
            f"🔊 TTS Service initialized "
            f"(backend={backend}, lang={language}, rate={speech_rate}x)"
        )
    
    def generate_audio(
        self,
        text: str,
        output_path: Path,
        speed: float = 1.0
    ) -> Path:
        """
        Convert text to speech audio file.
        
        Args:
            text: Text to convert
            output_path: Where to save audio file
            speed: Playback speed multiplier (1.0 = normal)
        
        Returns:
            Path to generated audio file
        
        Raises:
            TTSError: If generation fails
        
        PROCESS:
        1. Validate text
        2. Generate speech with gTTS
        3. Save to file
        4. Adjust speed if needed
        5. Return path
        """
        logger.info(f"🔊 Generating audio...")
        logger.info(f"   Text length: {len(text)} chars")
        logger.info(f"   Output: {output_path}")
        logger.info(f"   Backend: {self.backend}")
        
        if not text or not text.strip():
            raise TTSError("Text is empty")
        
        try:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Use appropriate backend
            if self.backend == "edge-tts":
                self._generate_edge_tts(text, output_path, speed)
            else:  # Default to gTTS
                self._generate_gtts(text, output_path, speed)
            
            duration = self.get_audio_duration(output_path)
            logger.info(f"✅ Audio generated: {output_path} ({duration}s)")
            return output_path, duration
            
        except Exception as e:
            raise TTSError(f"Failed to generate audio: {e}")
    
    def _generate_gtts(self, text: str, output_path: Path, speed: float) -> None:
        """
        Generate audio using Google TTS.
        
        Args:
            text: Text to convert
            output_path: Output file path
            speed: Speed multiplier
        """
        try:
            from gtts import gTTS
            
            # Generate speech
            tts = gTTS(
                text=text,
                lang=self.language,
                slow=self.slow
            )
            
            tts.save(str(output_path))
            
            # Adjust speed if needed
            if speed != 1.0:
                logger.info(f"   Adjusting speed to {speed}x...")
                adjusted = self._adjust_speed(output_path, speed)
                if adjusted != output_path:
                    # Replace original with adjusted
                    import shutil
                    shutil.move(str(adjusted), str(output_path))
        
        except ImportError:
            raise TTSError(
                "gTTS not installed. Run: pip install gTTS"
            )
    
    def _generate_edge_tts(self, text: str, output_path: Path, speed: float) -> None:
        """
        Generate audio using Microsoft Edge TTS.
        
        Args:
            text: Text to convert
            output_path: Output file path
            speed: Speed multiplier
        
        WHY EDGE TTS:
        - Higher quality voices
        - Faster generation
        - More natural sounding
        - Free to use
        """
        try:
            import edge_tts
            
            # Get voice for language
            voice = self.edge_voices.get(self.language, "en-US-AriaNeural")
            
            # Calculate rate (edge-tts uses percentage)
            # 1.0 = +0%, 1.3 = +30%, 1.5 = +50%
            rate_percent = f"+{int((speed * self.speech_rate - 1) * 100)}%"
            
            logger.info(f"   Voice: {voice}")
            logger.info(f"   Rate: {rate_percent}")
            
            # Run async generation
            asyncio.run(self._edge_tts_async(text, str(output_path), voice, rate_percent))
            
        except ImportError:
            raise TTSError(
                "edge-tts not installed. Run: pip install edge-tts"
            )
    
    async def _edge_tts_async(self, text: str, output_path: str, voice: str, rate: str) -> None:
        """
        Async helper for edge-tts generation.
        
        Args:
            text: Text to convert
            output_path: Output file path
            voice: Voice name
            rate: Speech rate (e.g., "+30%")
        """
        import edge_tts
        
        communicate = edge_tts.Communicate(text, voice, rate=rate)
        await communicate.save(output_path)
    
    def get_audio_duration(self, audio_path: Path) -> float:
        """
        Get duration of audio file in seconds.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Duration in seconds
        """
        try:
            cmd = [
                "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(audio_path)
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                return float(result.stdout.strip())
            return 0.0
        except Exception as e:
            logger.warning(f"Could not get audio duration: {e}")
            return 0.0

    def _adjust_speed(self, audio_path: Path, speed: float) -> Path:
        """
        Adjust audio playback speed.
        
        Args:
            audio_path: Path to audio file
            speed: Speed multiplier
        
        Returns:
            Path to adjusted audio file
        
        WHY:
        - Match narration to video duration
        - Slow down for clarity
        - Speed up to fit time
        
        HOW:
        - Uses ffmpeg to change tempo
        - Preserves pitch (doesn't sound chipmunk-like)
        """
        try:
            output_path = audio_path.parent / f"{audio_path.stem}_adjusted.mp3"
            
            cmd = [
                "ffmpeg",
                "-i", str(audio_path),
                "-filter:a", f"atempo={speed}",
                "-vn",  # No video
                str(output_path),
                "-y"  # Overwrite
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode != 0:
                logger.warning(f"Speed adjustment failed: {result.stderr}")
                return audio_path  # Return original
            
            logger.info(f"✅ Speed adjusted: {output_path}")
            return output_path
        
        except FileNotFoundError:
            logger.warning("ffmpeg not found, skipping speed adjustment")
            return audio_path
        except Exception as e:
            logger.warning(f"Speed adjustment failed: {e}")
            return audio_path
    
    def generate_timed_sentences(
        self,
        sentences: list[str],
        output_dir: Path,
        scene_index: int = 1,
        speed: float = 1.0
    ) -> list[dict]:
        """
        Generate audio for each sentence and measure durations.
        
        Args:
            sentences: List of sentences
            output_dir: Parent project directory
            scene_index: Index of the current scene
            speed: Playback speed
            
        Returns:
            List of dicts with {text, duration, path}
        """
        results = []
        output_dir = Path(output_dir)
        sentence_dir = output_dir / f"scene_{scene_index:02d}_snippets"
        sentence_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"🔊 Generating timed audio for {len(sentences)} sentences...")
        
        for i, sentence in enumerate(sentences, 1):
            snippet_path = sentence_dir / f"snippet_{i:02d}.mp3"
            try:
                # Use generate_audio which returns (path, duration)
                path, duration = self.generate_audio(sentence, snippet_path, speed)
                results.append({
                    "text": sentence,
                    "duration": duration,
                    "path": path
                })
            except Exception as e:
                logger.error(f"❌ Snippet {i} failed: {e}")
                
        return results

    def merge_audio_files(self, snippet_paths: list[Path], output_path: Path) -> float:
        """
        Merge multiple audio snippets into a single file.
        
        Args:
            snippet_paths: List of paths to snippet files
            output_path: Final output file path
            
        Returns:
            Total duration
        """
        try:
            # Use ffmpeg concat demuxer
            filter_file = output_path.parent / "concat_list.txt"
            with open(filter_file, "w") as f:
                for path in snippet_paths:
                    f.write(f"file '{path.absolute()}'\n")
            
            cmd = [
                "ffmpeg",
                "-f", "concat",
                "-safe", "0",
                "-i", str(filter_file),
                "-c", "copy",
                str(output_path),
                "-y"
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if filter_file.exists():
                filter_file.unlink()
                
            if result.returncode == 0:
                return self.get_audio_duration(output_path)
            else:
                logger.error(f"❌ Audio merge failed: {result.stderr}")
                return 0.0
        except Exception as e:
            logger.error(f"❌ Audio merge failed: {e}")
            return 0.0

    def generate_batch(
        self,
        texts: dict[str, str],
        output_dir: Path,
        speed: float = 1.0
    ) -> dict[str, Path]:
        """
        Generate audio for multiple texts.
        
        Args:
            texts: Dict mapping name → text
            output_dir: Directory to save audio files
            speed: Playback speed
        
        Returns:
            Dict mapping name → audio file path
        
        WHY:
        - Batch processing
        - Progress tracking
        - Organized output
        """
        results = {}
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"🔊 Generating audio for {len(texts)} items...")
        
        for i, (name, text) in enumerate(texts.items(), 1):
            logger.info(f"\n--- Item {i}/{len(texts)}: {name} ---")
            
            try:
                # Create filename
                safe_name = "".join(
                    c if c.isalnum() or c in (' ', '_') else ''
                    for c in name
                ).replace(' ', '_')
                
                output_path = output_dir / f"{safe_name}.mp3"
                
                # Generate audio
                audio_path = self.generate_audio(text, output_path, speed)
                results[name] = audio_path
            
            except TTSError as e:
                logger.error(f"❌ Failed: {e}")
        
        logger.info(f"\n✅ Generated {len(results)}/{len(texts)} audio files")
        return results


# ============================================================
# EXAMPLE USAGE & TESTING
# ============================================================

if __name__ == "__main__":
    """
    Test the TTS service.
    
    RUN:
        python -m backend.tts
    """
    
    print("\n" + "="*60)
    print("TESTING TTS SERVICE")
    print("="*60)
    
    # Create TTS service
    tts = TTSService()
    
    # Test text
    test_text = """
    Welcome to this educational video about the Pythagorean Theorem.
    In this scene, we'll explore what makes a triangle a right triangle.
    A right triangle is special because it has one angle that measures exactly 90 degrees.
    """
    
    # Generate audio
    try:
        audio_path = tts.generate_audio(
            test_text,
            output_path=Path("test_narration.mp3")
        )
        
        print(f"\n✅ Success! Audio saved to: {audio_path}")
        print(f"   File size: {audio_path.stat().st_size} bytes")
        print("\n🎵 Play the audio file to hear the narration!")
    
    except TTSError as e:
        print(f"\n❌ Failed: {e}")
