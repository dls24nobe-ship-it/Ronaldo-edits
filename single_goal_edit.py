#!/usr/bin/env python3
"""Create a vertical, single-continuous-sequence Ronaldo Short with velocity and shutter styling."""
import argparse, json, subprocess
from pathlib import Path

def run(cmd):
    subprocess.run(cmd, check=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True)
    p.add_argument("--start",type=float,required=True)
    p.add_argument("--end",type=float,required=True)
    p.add_argument("--output",default="ronaldo-single-goal-short.mp4")
    p.add_argument("--music",required=True)
    p.add_argument("--analysis-only",action="store_true")
    a=p.parse_args()
    src=Path(a.input); music=Path(a.music)
    if not src.is_file() or not music.is_file(): raise SystemExit("Missing source video or soundtrack.")
    if a.end<=a.start or not 4<=a.end-a.start<=18: raise SystemExit("Sequence must be 4–18 seconds.")
    meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","json",str(src)],text=True))
    duration=float(meta["format"]["duration"])
    if a.end>duration: raise SystemExit("Selected interval exceeds source duration.")
    if a.analysis_only:
        print(json.dumps({"status":"validated","start":a.start,"end":a.end,"duration":duration}))
        return

    raw="_single_sequence.mp4"
    run(["ffmpeg","-y","-ss",str(a.start),"-t",str(a.end-a.start),"-i",str(src),"-an","-vf","fps=60,format=yuv420p","-c:v","libx264","-preset","veryfast","-crf","17",raw])

    # Same source sequence: reverse teaser, then one forward action with a 3-stage velocity ramp.
    teaser="_reverse_teaser.mp4"
    run(["ffmpeg","-y","-sseof","-1.15","-i",raw,"-an","-vf",
         "reverse,setpts=0.72*(PTS-STARTPTS),scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30,eq=contrast=1.35:saturation=1.5,format=yuv420p",
         "-t","1.15","-c:v","libx264","-preset","veryfast","-crf","17",teaser])

    # Piecewise speed changes are made from the same uninterrupted source, not other goals.
    main="_velocity_main.mp4"
    graph=(
      "[0:v]trim=start=0:end=2.5,setpts=0.78*(PTS-STARTPTS)[a];"
      "[0:v]trim=start=2.5:end=4.5,setpts=1.55*(PTS-STARTPTS)[b];"
      "[0:v]trim=start=4.5,setpts=0.76*(PTS-STARTPTS)[c];"
      "[a][b][c]concat=n=3:v=1:a=0,"
      "scale=2200:3912:force_original_aspect_ratio=increase,"
      "crop=1080:1920:x='(iw-ow)/2+18*sin(t*34)':y='(ih-oh)/2+12*cos(t*29)',"
      "scale=1080:1920,eq=contrast=1.34:saturation=1.58:brightness=-0.025,"
      "unsharp=7:7:1.15,eq=brightness='if(lt(mod(t,1.875),0.055),0.78,if(lt(mod(t,1.875),0.10),-0.32,0))':eval=frame,"
      "fps=30,setsar=1,format=yuv420p[v]"
    )
    run(["ffmpeg","-y","-i",raw,"-filter_complex",graph,"-map","[v]","-an",
         "-c:v","libx264","-preset","medium","-crf","17",main])

    joined="_joined.mp4"
    join_graph=(
      "[0:v]setpts=PTS-STARTPTS,setsar=1[a];"
      "[1:v]setpts=PTS-STARTPTS,setsar=1[b];"
      "[a][b]concat=n=2:v=1:a=0,"
      "eq=brightness='if(lt(mod(t,2.0),0.065),0.95,if(lt(mod(t,2.0),0.11),-0.4,0))':eval=frame,"
      "format=yuv420p[v]"
    )
    run(["ffmpeg","-y","-i",teaser,"-i",main,"-filter_complex",join_graph,"-map","[v]","-an",
         "-c:v","libx264","-preset","medium","-crf","17",joined])
    run(["ffmpeg","-y","-i",joined,"-stream_loop","-1","-i",str(music),
         "-map","0:v:0","-map","1:a:0","-shortest","-c:v","copy","-c:a","aac","-b:a","192k",
         "-af","volume=0.95,afade=t=in:st=0:d=0.10,afade=t=out:st=9:d=0.6",
         "-movflags","+faststart",a.output])
    print("RENDER_OK "+a.output)

if __name__=="__main__": main()
