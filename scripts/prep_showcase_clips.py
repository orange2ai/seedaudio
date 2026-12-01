#!/usr/bin/env python3
"""
Pre-decode embedded video clips for zero-black-frame HTML showcase rendering.

Why this exists:
  Headless Chrome often drops frames or renders solid black boxes when seeking
  multiple <video> elements synchronously via currentTime during CDP export.
  Pre-extracting each clip into 30fps JPEG frame sequences + a curated mid-clip
  highlight poster (never frame 0!) guarantees 100% deterministic, zero-black-frame
  exports while keeping live <video> playback fast in browser preview mode.

Zero pip dependencies: Python 3 stdlib + ffmpeg / ffprobe.

Usage:
  python3 scripts/prep_showcase_clips.py \
    --out-dir assets \
    --fps 30 \
    --fix-lead-black \
    gta=assets/clip_gta.mp4 \
    nt=assets/clip_nexttoken.mp4@2.5 \
    js=assets/clip_jensen.mp4@2.0
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional


BLACK_RE = re.compile(
    r"black_start:(?P<start>[0-9.]+)\s+black_end:(?P<end>[0-9.]+)\s+black_duration:(?P<dur>[0-9.]+)"
)


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=nw=1:nk=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def detect_black_ranges(path: Path, min_dur: float = 0.05, pix_th: float = 0.10) -> list[tuple[float, float]]:
    proc = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(path),
            "-vf",
            f"blackdetect=d={min_dur}:pix_th={pix_th}",
            "-an",
            "-f",
            "null",
            "-",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )
    ranges: list[tuple[float, float]] = []
    for m in BLACK_RE.finditer(proc.stderr):
        ranges.append((float(m.group("start")), float(m.group("end"))))
    return ranges


def fix_leading_black_in_place(path: Path, black_end: float, fps: int) -> None:
    """Replace leading fade/black frames [0..pad_end] with a freeze of the first bright frame, preserving exact duration."""
    pad_end = round(black_end + 0.06, 3)
    sample_t = round(black_end + 0.10, 3)
    with tempfile.TemporaryDirectory(prefix="seedaudio-fixblack-") as td:
        td_path = Path(td)
        bright_jpg = td_path / "bright.jpg"
        fixed_mp4 = td_path / "fixed.mp4"

        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-ss",
                f"{sample_t:.3f}",
                "-i",
                str(path),
                "-frames:v",
                "1",
                "-q:v",
                "2",
                str(bright_jpg),
            ],
            check=True,
        )

        # Preserve video-only clip with exact same duration & keyframe density for clean preview seeking
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-loop",
                "1",
                "-t",
                f"{pad_end:.3f}",
                "-r",
                str(fps),
                "-i",
                str(bright_jpg),
                "-i",
                str(path),
                "-filter_complex",
                (
                    f"[0:v]fps={fps},format=yuv420p,setsar=1[a];"
                    f"[1:v]trim=start={pad_end:.3f},setpts=PTS-STARTPTS,fps={fps},format=yuv420p,setsar=1[b];"
                    f"[a][b]concat=n=2:v=1:a=0[v]"
                ),
                "-map",
                "[v]",
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "19",
                "-g",
                "15",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(fixed_mp4),
            ],
            check=True,
        )
        shutil.copy2(fixed_mp4, path)


def pick_poster_second(duration: float, black_ranges: list[tuple[float, float]], requested: Optional[float]) -> float:
    if requested is not None:
        return max(0.0, min(requested, max(0.0, duration - 0.05)))

    # Default candidate fractions avoid frame 0 (which frequently fades from black or shows title cards)
    for frac in (0.42, 0.55, 0.30, 0.68, 0.20, 0.80):
        cand = duration * frac
        in_black = any(s - 0.05 <= cand <= e + 0.05 for s, e in black_ranges)
        if not in_black:
            return round(cand, 3)
    return round(duration * 0.5, 3)


def parse_clip_spec(spec: str) -> tuple[str, Path, Optional[float]]:
    if "=" in spec:
        clip_id, rest = spec.split("=", 1)
    else:
        rest = spec
        clip_id = Path(rest.split("@", 1)[0]).stem

    poster_sec: Optional[float] = None
    if "@" in rest:
        path_str, sec_str = rest.rsplit("@", 1)
        try:
            poster_sec = float(sec_str)
            rest = path_str
        except ValueError:
            pass

    return clip_id.strip(), Path(rest).resolve(), poster_sec


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inspect clips for black frames, extract deterministic JPEG frame sequences, and save highlight posters."
    )
    parser.add_argument("--out-dir", required=True, help="Output assets directory (writes frames/<id>/, posters/<id>.jpg, clips_manifest.json)")
    parser.add_argument("--fps", type=int, default=30, help="Extraction frame rate matching export FPS (default: 30)")
    parser.add_argument("--quality", type=int, default=3, help="FFmpeg JPEG quality 2-31, lower is sharper (default: 3)")
    parser.add_argument(
        "--fix-lead-black",
        action="store_true",
        help="Automatically replace leading black frames (black_start <= 0.05s) with the first bright frame in place",
    )
    parser.add_argument(
        "clips",
        nargs="+",
        help="Clip specs: id=path/to/clip.mp4[@poster_sec] (or bare path/to/clip.mp4)",
    )
    args = parser.parse_args()

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("ffmpeg and ffprobe are required in PATH.", file=sys.stderr)
        return 2

    out_dir = Path(args.out_dir).resolve()
    frames_root = out_dir / "frames"
    posters_root = out_dir / "posters"
    frames_root.mkdir(parents=True, exist_ok=True)
    posters_root.mkdir(parents=True, exist_ok=True)

    manifest: dict[str, dict] = {}
    for spec in args.clips:
        clip_id, clip_path, poster_override = parse_clip_spec(spec)
        if not clip_path.exists():
            print(f"Clip not found: {clip_path}", file=sys.stderr)
            return 2

        dur = probe_duration(clip_path)
        blacks = detect_black_ranges(clip_path)
        lead_fixed = False

        if blacks and blacks[0][0] <= 0.05:
            lead_end = blacks[0][1]
            print(f"[{clip_id}] Leading black frames detected: 0.00s -> {lead_end:.3f}s")
            if args.fix_lead_black and lead_end + 0.15 < dur:
                print(f"[{clip_id}] Freezing first bright frame to repair leading black (preserving duration {dur:.3f}s)...")
                fix_leading_black_in_place(clip_path, lead_end, args.fps)
                blacks = detect_black_ranges(clip_path)
                lead_fixed = True
                print(f"[{clip_id}] Post-fix black ranges: {blacks or 'CLEAN (zero black frames)'}")
        elif blacks:
            print(f"[{clip_id}] Mid/tail black ranges detected (not leading): {blacks}")
        else:
            print(f"[{clip_id}] Clean: zero black frames ({dur:.2f}s)")

        # Extract deterministic frame sequence
        clip_frames_dir = frames_root / clip_id
        if clip_frames_dir.exists():
            shutil.rmtree(clip_frames_dir)
        clip_frames_dir.mkdir(parents=True, exist_ok=True)

        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(clip_path),
                "-vf",
                f"fps={args.fps}",
                "-q:v",
                str(args.quality),
                str(clip_frames_dir / "%04d.jpg"),
            ],
            check=True,
        )
        frame_count = len(list(clip_frames_dir.glob("*.jpg")))

        # Save curated mid-clip highlight poster (never blind frame 0)
        poster_sec = pick_poster_second(dur, blacks, poster_override)
        poster_path = posters_root / f"{clip_id}.jpg"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-ss",
                f"{poster_sec:.3f}",
                "-i",
                str(clip_path),
                "-frames:v",
                "1",
                "-q:v",
                "2",
                str(poster_path),
            ],
            check=True,
        )

        manifest[clip_id] = {
            "source": str(clip_path),
            "duration": round(dur, 4),
            "fps": args.fps,
            "frameCount": frame_count,
            "framesDir": f"frames/{clip_id}",
            "poster": f"posters/{clip_id}.jpg",
            "posterSec": poster_sec,
            "leadBlackFixed": lead_fixed,
            "remainingBlackRanges": blacks,
        }
        print(f"[{clip_id}] Extracted {frame_count} frames @ {args.fps}fps | poster @ {poster_sec:.2f}s -> {poster_path.name}")

    manifest_path = out_dir / "clips_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nWrote manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
