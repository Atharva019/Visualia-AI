"""
Thumbnail Generator — Extracts thumbnail at 10% of video duration (V2)

Uses FFmpeg to capture a representative content frame instead of
a hardcoded 3s timestamp that often captures fade-in title cards.
"""

import logging
import subprocess

logger = logging.getLogger(__name__)


def generate_thumbnail(video_path: str, output_path: str,
                        total_duration_seconds: int) -> str:
    """
    Extract a thumbnail from a video at 10% of total duration.

    Args:
        video_path: Path to the input MP4 video
        output_path: Path to save the thumbnail JPEG
        total_duration_seconds: Total video duration in seconds

    Returns:
        Path to the saved thumbnail

    Raises:
        subprocess.CalledProcessError: If FFmpeg fails
    """
    seek_seconds = max(5, int(total_duration_seconds * 0.10))
    seek_time    = f"00:{seek_seconds // 60:02d}:{seek_seconds % 60:02d}"

    cmd = [
        "ffmpeg", "-y",
        "-i",       video_path,
        "-ss",      seek_time,
        "-vframes", "1",
        "-q:v",     "2",
        output_path
    ]

    logger.info(f"[thumbnail] Extracting frame at {seek_time} → {output_path}")
    subprocess.run(cmd, check=True, capture_output=True)
    logger.info(f"[thumbnail] ✅ Thumbnail saved: {output_path}")
    return output_path
