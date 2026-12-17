#!/usr/bin/env python3
import subprocess
from pathlib import Path

SRC = "goals.ogv"
OUTDIR = Path("clips")
OUTDIR.mkdir(exist_ok=True)

# Selected moments spread across the 48-goal compilation; short excerpts keep
# the montage moving while preserving each goal's approach and finish.
SEGMENTS = [
    (7.5, 3.2), (31.0, 3.2), (48.0, 3.2), (72.0, 3.2),
    (84.0, 3.2), (112.0, 3.2), (132.0, 3.2), (160.0, 3.2),
    (176.0, 3.2), (196.0, 3.2), (224.0, 3.2), (248.0, 3.2),
    (260.0, 3.2),
]

def run(args):
    subprocess.run(args, check=True)

parts = []
for i, (start, duration) in enumerate(SEGMENTS):
    out = OUTDIR / f"part_{i:02d}.mp4"
    # Portrait crop centered on the play, punchy grade, subtle progressive zoom,
    # and a brief white impact flash at each cut. No source audio is retained.
    vf = (
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920:(in_w-1080)/2:(in_h-1920)/2,"
        "fps=30,eq=contrast=1.12:saturation=1.18:brightness=0.01,"
        "unsharp=5:5:0.65:3:3:0.25,"
        "zoompan=z='min(zoom+0.0007,1.045)':d=1:s=1080x1920:fps=30,"
        "drawbox=x=0:y=0:w=iw:h=ih:color=white@0.72:t=fill:enable='lt(t,0.055)'"
    )
    run([
        "ffmpeg","-hide_banner","-loglevel","error","-y",
        "-ss",str(start),"-i",SRC,"-t",str(duration),
        "-vf",vf,"-an","-c:v","libx264","-preset","veryfast",
        "-crf","19","-pix_fmt","yuv420p","-r","30",str(out)
    ])
    parts.append(out)

concat = Path("concat.txt")
concat.write_text("".join(f"file '{p.resolve()}'\n" for p in parts), encoding="utf-8")
run([
    "ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat",
    "-safe","0","-i",str(concat),"-an","-c:v","libx264","-preset","medium",
    "-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",
    "Ronaldo_Multi_Clip_Edit_Silent.mp4"
])
run([
    "ffprobe","-v","error","-show_entries",
    "format=duration:stream=width,height,codec_name","-of","default=noprint_wrappers=1",
    "Ronaldo_Multi_Clip_Edit_Silent.mp4"
])
