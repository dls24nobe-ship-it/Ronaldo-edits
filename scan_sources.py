#!/usr/bin/env python3
import subprocess, sys
from pathlib import Path

def run(args):
    subprocess.run(args, check=True)

def sheets(src, prefix, duration, interval=4, window=80):
    out = Path("contact")
    out.mkdir(exist_ok=True)
    for start in range(0, duration, window):
        length = min(window, duration-start)
        dest = out / f"{prefix}_{start:03d}s.jpg"
        vf = f"fps=1/{interval},scale=320:180,tile=5x4"
        run(["ffmpeg","-hide_banner","-loglevel","error","-y","-ss",str(start),"-t",str(length),"-i",src,
             "-vf",vf,"-frames:v","1","-q:v","3",str(dest)])
        print(dest)

sheets("goals.ogv","goals",271)
sheets("tribute.ogv","tribute",397)
