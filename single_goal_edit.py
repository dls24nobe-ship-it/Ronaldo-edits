#!/usr/bin/env python3
"""Render one continuous Ronaldo goal with a reverse teaser, shutter hit and velocity ramp."""
import argparse, json, subprocess
from pathlib import Path

def run(cmd):
    subprocess.run(cmd, check=True)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--start", type=float, required=True)
    p.add_argument("--end", type=float, required=True)
    p.add_argument("--output", default="ronaldo-complete-goal-pro.mp4")
    p.add_argument("--music", required=True)
    a = p.parse_args()
    src, music = Path(a.input), Path(a.music)
    if not src.is_file() or not music.is_file():
        raise SystemExit("Missing source video or soundtrack.")
    if a.end <= a.start or not 6.5 <= a.end-a.start <= 12:
        raise SystemExit("Goal sequence must be 6.5–12 seconds.")
    meta = json.loads(subprocess.check_output(
        ["ffprobe","-v","error","-show_entries","format=duration","-of","json",str(src)], text=True))
    duration = float(meta["format"]["duration"])
    if a.end > duration:
        raise SystemExit("Selected interval exceeds source duration.")

    raw = "_goal_continuous.mp4"
    run(["ffmpeg","-y","-ss",str(a.start),"-t",str(a.end-a.start),"-i",str(src),
         "-an","-vf","fps=60,format=yuv420p","-c:v","libx264","-preset","veryfast","-crf","16",raw])

    # The teaser is reversed from the actual scoring moment, not an unrelated shot.
    teaser = "_goal_reverse_teaser.mp4"
    run(["ffmpeg","-y","-ss","4.0","-t","0.5","-i",raw,"-an","-vf",
         "reverse,setpts=0.78*(PTS-STARTPTS),"
         "crop=w=iw/1.78:h=ih:x='(iw-ow)*0.52':y=0,"
         "scale=1080:1920,eq=contrast=1.38:saturation=1.55,"
         "fps=30,setsar=1,format=yuv420p",
         "-c:v","libx264","-preset","veryfast","-crf","17",teaser])

    # Four speed zones from the SAME uninterrupted goal: build-up, acceleration,
    # slow-motion ball/goal impact, then quick celebration.
    graph = (
      "[0:v]trim=start=0:end=2.7,setpts=0.82*(PTS-STARTPTS)[a];"
      "[0:v]trim=start=2.7:end=4.45,setpts=0.62*(PTS-STARTPTS)[b];"
      "[0:v]trim=start=4.45:end=5.45,setpts=1.85*(PTS-STARTPTS)[c];"
      "[0:v]trim=start=5.45,setpts=0.82*(PTS-STARTPTS)[d];"
      "[a][b][c][d]concat=n=4:v=1:a=0,"
      "crop=w=iw/1.78:h=ih:x='(iw-ow)*0.52+if(between(t,4.6,5.5),14*sin(t*90),0)':y='if(between(t,4.6,5.5),8*cos(t*85),0)',"
      "scale=1080:1920,"
      "eq=contrast=1.32:saturation=1.48:brightness=-0.018,"
      "unsharp=5:5:0.9,"
      "drawbox=x=0:y=0:w=iw/6:h=ih:color=black@0.78:t=fill:enable='lt(t,0.17)',"
      "drawbox=x=iw/6:y=0:w=iw/6:h=ih:color=black@0.78:t=fill:enable='lt(t,0.17)',"
      "drawbox=x=iw/3:y=0:w=iw/6:h=ih:color=black@0.78:t=fill:enable='lt(t,0.17)',"
      "drawbox=x=iw/2:y=0:w=iw/6:h=ih:color=black@0.78:t=fill:enable='lt(t,0.17)',"
      "drawbox=x=2*iw/3:y=0:w=iw/6:h=ih:color=black@0.78:t=fill:enable='lt(t,0.17)',"
      "drawbox=x=5*iw/6:y=0:w=iw/6:h=ih:color=black@0.78:t=fill:enable='lt(t,0.17)',"
      "eq=brightness='if(between(t,4.92,5.02),0.72,if(between(t,5.02,5.10),-0.18,0))':eval=frame,"
      "fps=30,setsar=1,format=yuv420p[v]"
    )
    main = "_goal_velocity_shutter.mp4"
    run(["ffmpeg","-y","-i",raw,"-filter_complex",graph,"-map","[v]","-an",
         "-c:v","libx264","-preset","medium","-crf","17",main])

    joined = "_goal_teaser_joined.mp4"
    join_graph = (
      "[0:v]setpts=PTS-STARTPTS,setsar=1[a];"
      "[1:v]setpts=PTS-STARTPTS,setsar=1[b];"
      "[a][b]concat=n=2:v=1:a=0,format=yuv420p[v]"
    )
    run(["ffmpeg","-y","-i",teaser,"-i",main,"-filter_complex",join_graph,
         "-map","[v]","-an","-c:v","libx264","-preset","medium","-crf","17",joined])
    run(["ffmpeg","-y","-i",joined,"-i",str(music),"-map","0:v:0","-map","1:a:0",
         "-shortest","-c:v","copy","-c:a","aac","-b:a","192k",
         "-af","volume=0.92,afade=t=in:st=0:d=0.08,afade=t=out:st=8:d=0.7",
         "-movflags","+faststart",a.output])
    print("RENDER_OK " + a.output)

if __name__ == "__main__":
    main()

# Re-render trigger: pro complete-goal sequence workflow.
