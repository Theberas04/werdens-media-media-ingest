#!/usr/bin/env python3
"""Encode the README console captures as a small H.264 tour (requires FFmpeg)."""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGES = [
    ROOT / "docs/screenshots/01-help.jpg",
    ROOT / "docs/screenshots/02-resultaat.jpg",
    ROOT / "docs/screenshots/03-manifest.jpg",
]
OUTPUT = ROOT / "docs/video/media-ingest-console-demo.mp4"
SCRATCH = Path(tempfile.gettempdir())
DURATION = 5


def run(args: list[str]) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(args, text=True, capture_output=True)
    if result.returncode:
        raise SystemExit(result.stderr or f"Command faalde: {args[0]}")
    return result


def main() -> None:
    for path in IMAGES:
        if not path.is_file():
            raise SystemExit(f"Schermafbeelding ontbreekt: {path}")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="wm-video-", dir=SCRATCH) as tmp:
        temp = Path(tmp)
        clips = []
        for index, image in enumerate(IMAGES, 1):
            clip = temp / f"clip-{index}.mp4"
            vf = (
                "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,"
                "zoompan=z='min(1+0.00035*on,1.04)':d=1:"
                "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1280x720:fps=30,"
                f"fade=t=in:st=0:d=0.25,fade=t=out:st={DURATION-0.25}:d=0.25,"
                "scale=in_range=pc:out_range=tv,format=yuv420p"
            )
            run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-loop", "1", "-framerate", "30", "-i", str(image),
                "-t", str(DURATION), "-vf", vf, "-an", "-c:v", "libx264",
                "-preset", "slow", "-crf", "22", "-pix_fmt", "yuv420p", "-color_range", "tv",
                "-movflags", "+faststart", str(clip),
            ])
            clips.append(clip)
        concat = temp / "clips.txt"
        concat.write_text("".join(f"file '{p.as_posix()}'\n" for p in clips), encoding="utf-8")
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat),
            "-c", "copy", "-movflags", "+faststart", str(OUTPUT),
        ])
    probe = run([
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_name,width,height,pix_fmt,nb_frames:format=duration,size",
        "-of", "json", str(OUTPUT),
    ])
    metadata = json.loads(probe.stdout)
    stream = metadata["streams"][0]
    duration = float(metadata["format"]["duration"])
    frames = int(stream.get("nb_frames", 0))
    assert (stream["codec_name"], stream["width"], stream["height"], stream["pix_fmt"]) == ("h264", 1280, 720, "yuv420p"), stream
    assert 14.8 <= duration <= 15.3 and frames >= 400, metadata
    print(json.dumps({"file": str(OUTPUT), "duration_s": duration, "frames": frames, "size_bytes": OUTPUT.stat().st_size, "codec": stream["codec_name"], "resolution": f"{stream['width']}x{stream['height']}", "pixel_format": stream["pix_fmt"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
