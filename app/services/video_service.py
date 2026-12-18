import hashlib
import logging
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# Output directory for converted Telegram video bubble notes
DEFAULT_VIDEO_NOTES_DIR = Path("data/uploads/video_notes")


def get_ffmpeg_bin() -> Optional[str]:
    """Locate FFmpeg executable via imageio_ffmpeg or system PATH."""
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and os.path.exists(exe):
            return exe
    except Exception as e:
        logger.debug(f"imageio_ffmpeg lookup failed: {e}")

    # Fallback to system PATH
    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        return sys_ffmpeg

    return None


def get_video_info(video_path: Path | str) -> Dict[str, Any]:
    """
    Extract duration, width, height, and audio stream presence using ffmpeg stderr output.
    """
    info: Dict[str, Any] = {
        "duration": 0.0,
        "width": 0,
        "height": 0,
        "is_square": False,
        "has_audio": False,
    }
    p = Path(video_path)
    if not p.is_file():
        return info

    ffmpeg_bin = get_ffmpeg_bin()
    if not ffmpeg_bin:
        return info

    try:
        cmd = [ffmpeg_bin, "-i", str(p)]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        output = res.stderr or res.stdout

        # Parse Duration: 00:00:15.34
        dur_match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", output)
        if dur_match:
            hours = float(dur_match.group(1))
            mins = float(dur_match.group(2))
            secs = float(dur_match.group(3))
            info["duration"] = round(hours * 3600 + mins * 60 + secs, 2)

        # Parse Resolution: Video: ... 1920x1080
        res_match = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", output)
        if res_match:
            info["width"] = int(res_match.group(1))
            info["height"] = int(res_match.group(2))
            info["is_square"] = (info["width"] == info["height"])

        # Check for Audio stream
        if "Audio:" in output:
            info["has_audio"] = True

    except Exception as ex:
        logger.warning(f"Failed to probe video info for {p}: {ex}")

    return info


def is_valid_square_mp4(video_path: Path | str, max_duration: int = 60) -> bool:
    """Check if a video file already meets Telegram Video Note requirements."""
    p = Path(video_path)
    if not p.is_file() or p.suffix.lower() != ".mp4":
        return False

    info = get_video_info(p)
    return info["is_square"] and (0 < info["duration"] <= (max_duration + 1.0))


def convert_to_video_note_bubble(
    input_path: Path | str,
    output_path: Optional[Path | str] = None,
    target_size: int = 480,
    max_duration: int = 60,
) -> Optional[Path]:
    """
    Compress and transform any video into a 1:1 circular Telegram Video Note bubble MP4.
    
    Processing steps:
    1. Center-crops to 1:1 square: crop=min(iw,ih):min(iw,ih)
    2. Scales to target diameter (e.g. 480x480)
    3. Caps duration to max_duration (default 60s)
    4. Encodes to H.264 (yuv420p) + AAC audio with faststart metadata
    5. Caches converted file to avoid duplicate conversions
    """
    p = Path(input_path).resolve()
    if not p.is_file():
        logger.error(f"Input video file not found: {input_path}")
        return None

    ffmpeg_bin = get_ffmpeg_bin()
    if not ffmpeg_bin:
        logger.error("FFmpeg binary not available; cannot convert video note bubble.")
        return None

    # Determine destination path
    if output_path is None:
        out_dir = DEFAULT_VIDEO_NOTES_DIR.resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        # Create unique signature based on file path, mtime, and size
        stat = p.stat()
        cache_sig = hashlib.md5(f"{p.name}_{stat.st_size}_{stat.st_mtime}_{target_size}_{max_duration}".encode()).hexdigest()[:12]
        dest = out_dir / f"{p.stem}_{cache_sig}_bubble.mp4"
    else:
        dest = Path(output_path).resolve()
        dest.parent.mkdir(parents=True, exist_ok=True)

    # Return cached conversion if it already exists and is non-empty
    if dest.is_file() and dest.stat().st_size > 0:
        logger.info(f"Reusing cached video note bubble: {dest.name}")
        return dest

    logger.info(f"Converting video '{p.name}' to Telegram circular video note (size: {target_size}x{target_size}, max: {max_duration}s)...")

    # Filter: crop to center square, scale to target diameter
    vf_filter = f"crop=min(iw\\,ih):min(iw\\,ih),scale={target_size}:{target_size}"

    cmd = [
        ffmpeg_bin,
        "-y",
        "-i", str(p),
        "-vf", vf_filter,
        "-t", str(max_duration),
        "-c:v", "libx264",
        "-preset", "faster",
        "-crf", "26",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "64k",
        "-movflags", "+faststart",
        str(dest),
    ]

    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if res.returncode == 0 and dest.is_file() and dest.stat().st_size > 0:
            size_kb = dest.stat().st_size / 1024
            logger.info(f"✅ Video note bubble converted successfully: {dest.name} ({size_kb:.1f} KB)")
            return dest
        else:
            logger.error(f"FFmpeg failed (exit code {res.returncode}): {res.stderr}")
            return None
    except Exception as ex:
        logger.error(f"Error during video note conversion: {ex}")
        return None
