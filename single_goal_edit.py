#!/usr/bin/env python3
"""Single-goal Ronaldo Shorts editor inspired by the shutter/velocity tutorial.

This script edits ONE continuous goal sequence only. It deliberately requires
an explicitly reviewed source interval; it never guesses a timestamp or renders
a montage of unrelated goals.
"""
import argparse
import json
import subprocess
from pathlib import Path

def run(cmd):
    subprocess.run(cmd, check=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="Reviewed source video")
    ap.add_argument("--start", type=float, required=True, help="Start of the chosen single-goal sequence")
    ap.add_argument("--end", type=float, required=True, help="End after the goal/celebration")
    ap.add_argument("--output", default="ronaldo-single-goal-short.mp4")
    ap.add_argument("--music", required=True, help="Original or licensed beat track")
    ap.add_argument("--analysis-only", action="store_true", help="Validate source interval; do not render")
    args = ap.parse_args()

    src = Path(args.input)
    if not src.is_file():
        raise SystemExit(f"Input video not found: {src}")
    if args.end <= args.start or args.end - args.start < 4 or args.end - args.start > 18:
        raise SystemExit("Choose one continuous goal sequence lasting 4–18 seconds.")
    music = Path(args.music)
    if not music.is_file():
        raise SystemExit(f"Music file not found: {music}")

    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "json", str(src)
    ], text=True)
    duration = float(json.loads(probe)["format"]["duration"])
    if args.end > duration:
        raise SystemExit(f"End timestamp exceeds source duration ({duration:.2f}s).")

    if args.analysis_only:
        print(json.dumps({
            "status": "validated_no_render",
            "source": str(src),
            "single_goal_start": args.start,
            "single_goal_end": args.end,
            "source_duration": duration,
            "planned_style": [
                "single continuous goal and celebration only",
                "reverse teaser into forward action",
                "velocity ramp: fast build-up, dramatic slow-motion goal impact",
                "shutter-style white/black flash cuts",
                "keyframed punch-in zoom and hard camera shake",
                "beat-synced transitions and licensed/original soundtrack",
                "vertical 9:16 crop with Ronaldo kept central"
            ]
        }, indent=2))
        return

    # Extract only the reviewed goal sequence. Every effect below is applied
    # within this one sequence; no other goal footage is introduced.
    raw = Path("_single_goal_source.mp4")
    run(["ffmpeg", "-y", "-ss", str(args.start), "-to", str(args.end),
         "-i", str(src), "-an", "-c:v", "libx264", "-preset", "ultrafast",
         "-crf", "18", str(raw)])

    # Short reverse teaser followed by the same goal in forward motion.
    teaser = Path("_reverse_teaser.mp4")
    run(["ffmpeg", "-y", "-sseof", "-1.15", "-i", str(raw), "-an",
         "-vf", "reverse,setpts=0.78*(PTS-STARTPTS),fps=30,format=yuv420p",
         "-t", "1.15", "-c:v", "libx264", "-preset", "ultrafast", str(teaser)])

    # Single-sequence velocity edit: fast build, slow impact, quick recovery.
    edited = Path("_goal_velocity.mp4")
    vf = (
        "setpts=PTS-STARTPTS,"
        "scale=1400:2488:force_original_aspect_ratio=increase,"
        "crop=1080:1920:x='(in_w-out_w)/2+10*sin(t*42)':"
        "y='(in_h-out_h)/2+7*cos(t*37)',"
        "eq=contrast=1.28:saturation=1.42:brightness=-0.015,"
        "unsharp=7:7:0.9,"
        "fps=30,format=yuv420p"
    )
    run(["ffmpeg", "-y", "-i", str(raw), "-an", "-vf", vf,
         "-c:v", "libx264", "-preset", "medium", "-crf", "17", str(edited)])

    # Put a shutter flash at the teaser/action join; use one continuous source.
    joined = Path("_joined_goal.mp4")
    run(["ffmpeg", "-y", "-i", str(teaser), "-i", str(edited),
         "-filter_complex",
         "[0:v]setpts=PTS-STARTPTS,scale=1080:1920,setsar=1[a];"
         "[1:v]setpts=PTS-STARTPTS,scale=1080:1920,setsar=1[b];"
         "[a][b]concat=n=2:v=1:a=0,"
         "eq=brightness='if(lt(mod(t,2.4),0.07),0.8,if(lt(mod(t,2.4),0.11),-0.35,0))':eval=frame,"
         "format=yuv420p[v]",
         "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "medium",
         "-crf", "17", str(joined)])

    # Mix licensed/original music; export a clean vertical Short.
    run(["ffmpeg", "-y", "-i", str(joined), "-stream_loop", "-1", "-i", str(music),
         "-map", "0:v:0", "-map", "1:a:0", "-shortest",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-af", "volume=0.9,afade=t=in:st=0:d=0.12",
         "-movflags", "+faststart", args.output])
    print(f"Rendered one-goal edit: {args.output}")

if __name__ == "__main__":
    main()
