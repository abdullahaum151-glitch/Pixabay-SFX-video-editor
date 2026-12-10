from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from urllib.parse import quote

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Pixabay SFX Video Editor")

WORKSPACE = Path(os.getenv("PIXABAY_SFX_WORKSPACE", "./.workspace")).resolve()
VIDEO_DIR = WORKSPACE / "videos"
SFX_DIR = WORKSPACE / "sfx"
OUTPUT_DIR = WORKSPACE / "renders"


def _ensure_dirs() -> None:
    for directory in (VIDEO_DIR, SFX_DIR, OUTPUT_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def _safe_file(directory: Path, filename: str) -> Path:
    """Resolve a simple filename strictly inside its designated workspace folder."""
    if Path(filename).name != filename or filename in {"", ".", ".."}:
        raise ValueError("Use a filename only, without folder paths.")
    path = (directory / filename).resolve()
    if path.parent != directory.resolve():
        raise ValueError("Invalid file path.")
    if not path.is_file():
        raise FileNotFoundError(f"File not found in workspace: {filename}")
    return path


def _require_binary(name: str) -> str:
    binary = shutil.which(name)
    if not binary:
        raise RuntimeError(f"{name} was not found. Install FFmpeg and make sure it is on PATH.")
    return binary


@mcp.tool()
def pixabay_sfx_search_url(query: str) -> str:
    """Create a link to search sound effects on Pixabay's official website.

    This tool does not scrape Pixabay or download files. Open the returned URL,
    review the asset's license, and download it through Pixabay's own interface.
    """
    cleaned = " ".join(query.split())
    if not cleaned:
        raise ValueError("Enter a sound-effect search phrase.")
    return "https://pixabay.com/sound-effects/search/" + quote(cleaned, safe="") + "/"


@mcp.tool()
def list_workspace_files() -> dict:
    """List video, SFX, and rendered files already uploaded to the private workspace."""
    _ensure_dirs()
    return {
        "videos": sorted(p.name for p in VIDEO_DIR.iterdir() if p.is_file()),
        "sound_effects": sorted(p.name for p in SFX_DIR.iterdir() if p.is_file()),
        "renders": sorted(p.name for p in OUTPUT_DIR.iterdir() if p.is_file()),
        "workspace_note": "Files must be uploaded to the service workspace; Claude chat attachments are not automatically visible here.",
    }


@mcp.tool()
def inspect_video(filename: str) -> dict:
    """Read basic duration, dimensions, and audio-stream metadata for a workspace video."""
    _ensure_dirs()
    video = _safe_file(VIDEO_DIR, filename)
    ffprobe = _require_binary("ffprobe")
    result = subprocess.run(
        [
            ffprobe, "-v", "error", "-show_entries",
            "format=duration:stream=codec_type,width,height",
            "-of", "json", str(video),
        ],
        capture_output=True, text=True, check=True, timeout=30,
    )
    import json
    return json.loads(result.stdout)


@mcp.tool()
def mix_sound_effect(
    video_filename: str,
    sfx_filename: str,
    output_filename: str,
    start_seconds: float,
    volume: float = 0.7,
) -> dict:
    """Mix one user-provided SFX into a video at a chosen timestamp and export MP4.

    The source video's existing audio is preserved. This initial MVP supports one
    SFX per render. Use filenames only; media must already be in the private workspace.
    """
    _ensure_dirs()
    if start_seconds < 0:
        raise ValueError("start_seconds must be zero or greater.")
    if not 0.0 <= volume <= 2.0:
        raise ValueError("volume must be between 0.0 and 2.0.")
    if Path(output_filename).name != output_filename or not output_filename.lower().endswith(".mp4"):
        raise ValueError("output_filename must be a simple .mp4 filename.")
    if Path(output_filename).name in {"", ".", ".."}:
        raise ValueError("Invalid output filename.")

    video = _safe_file(VIDEO_DIR, video_filename)
    sfx = _safe_file(SFX_DIR, sfx_filename)
    output = (OUTPUT_DIR / output_filename).resolve()
    if output.parent != OUTPUT_DIR.resolve():
        raise ValueError("Invalid output path.")
    if output.exists():
        raise FileExistsError("That output filename already exists. Choose a new name.")

    ffmpeg = _require_binary("ffmpeg")
    filter_complex = (
        f"[1:a]volume={volume},adelay={int(start_seconds * 1000)}|{int(start_seconds * 1000)}[sfx];"
        "[0:a][sfx]amix=inputs=2:duration=first:dropout_transition=2[aout]"
    )
    command = [
        ffmpeg, "-hide_banner", "-y", "-i", str(video), "-i", str(sfx),
        "-filter_complex", filter_complex,
        "-map", "0:v:0", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", str(output),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=3600)
    if result.returncode != 0:
        raise RuntimeError("FFmpeg render failed: " + result.stderr[-3000:])
    return {
        "status": "rendered",
        "output_file": output.name,
        "output_path": str(output),
        "note": "Original video audio was retained and mixed with the selected SFX.",
    }


def main() -> None:
    _ensure_dirs()
    host = os.getenv("MCP_HOST", "127.0.0.1")
    port = int(os.getenv("MCP_PORT", "8000"))
    mcp.settings.host = host
    mcp.settings.port = port
    mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main()
