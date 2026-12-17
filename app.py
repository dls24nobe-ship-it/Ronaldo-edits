"""Beat-synced cinematic Shorts renderer. Uses only locally approved media."""
from __future__ import annotations
import argparse, json, shutil, subprocess, random
from datetime import date
from pathlib import Path
import librosa
import numpy as np

ROOT=Path(__file__).parent
CLIPS=ROOT/"approved_clips"; MUSIC=ROOT/"assets"/"music"; OUT=ROOT/"output"
OUT.mkdir(exist_ok=True)
APPROVED={"owned","licensed","permission_granted"}

def run(cmd):
    p=subprocess.run(cmd,capture_output=True,text=True)
    if p.returncode: raise RuntimeError(p.stderr[-3500:])

def beat_cuts(audio_path:Path,duration:float):
    y,sr=librosa.load(str(audio_path),sr=22050,mono=True,duration=duration)
    tempo,frames=librosa.beat.beat_track(y=y,sr=sr,units="time")
    beats=[float(t) for t in frames if 0.35<float(t)<duration-0.25]
    cuts=[0.0]; min_len=1.25; max_len=3.8
    for beat in beats:
        if min_len <= beat-cuts[-1] <= max_len: cuts.append(beat)
    if duration-cuts[-1] < min_len and len(cuts)>1: cuts.pop()
    cuts.append(float(duration))
    bpm=float(np.asarray(tempo).reshape(-1)[0])
    return cuts,bpm

def media_duration(path:Path)->float:
    result=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(path)],capture_output=True,text=True,check=True)
    return max(0.0,float(result.stdout.strip()))

def video_filter(effect:str, speed:float, segment_duration:float):
    fps=30
    frames=max(1,int(segment_duration*fps))
    base=("setpts=PTS/"+str(max(.5,min(2.0,float(speed))))+
          ",scale=1080:1920:force_original_aspect_ratio=increase,"
          "crop=1080:1920,setsar=1,fps=30")
    looks={
      "cinematic":",eq=contrast=1.16:saturation=1.18:brightness=-0.015,unsharp=5:5:0.65,vignette=PI/5",
      "vibrant":",eq=contrast=1.12:saturation=1.38,unsharp=5:5:0.55",
      "dramatic":",eq=contrast=1.28:saturation=0.92:brightness=-0.025,unsharp=5:5:0.7,vignette=PI/4",
      "clean":",eq=contrast=1.06:saturation=1.08,unsharp=5:5:0.35",
    }
    look=looks.get(effect,looks["cinematic"])
    return (base+look+
       f",zoompan=z='min(zoom+0.0009,1.075)':d=1:s=1080x1920:fps={fps},"
       f"fade=t=in:st=0:d=0.10,fade=t=out:st={max(0,segment_duration-0.10):.3f}:d=0.10")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--config",default="render_job.json")
    args=parser.parse_args()
    for tool in ("ffmpeg","ffprobe"):
        if not shutil.which(tool): raise RuntimeError(f"{tool} must be installed and on PATH")
    manifest_path=ROOT/"rights_manifest.json"
    if not manifest_path.exists(): raise RuntimeError("Create rights_manifest.json from rights_manifest.example.json.")
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
    cfg_path=ROOT/args.config
    cfg=json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else {}
    duration=max(30,min(45,int(cfg.get("duration",35))))
    music_meta=manifest.get("music",{})
    music=MUSIC/music_meta.get("filename","")
    if music_meta.get("rights_status") not in APPROVED or not music.is_file():
        raise RuntimeError("Add rights-cleared music to assets/music and approve it in rights_manifest.json.")
    approved={x["filename"]:x for x in manifest.get("clips",[]) if x.get("rights_status") in APPROVED}
    requested=cfg.get("clips") or [{"filename":n} for n in approved]
    selected=[]
    for item in requested:
        name=item.get("filename")
        if name not in approved: raise RuntimeError(f"Clip is not rights-approved in manifest: {name}")
        path=CLIPS/name
        if path.is_file(): selected.append((path,item))
    if not selected: raise RuntimeError("No approved local clips found in approved_clips/.")
    # Stable daily seed: each scheduled run gets a new clip order and trim selection,
    # while rerunning the same date remains reproducible.
    rng=random.Random(date.today().isoformat())
    rng.shuffle(selected)
    clip_durations={path:media_duration(path) for path,_ in selected}
    cuts,bpm=beat_cuts(music,duration)
    segments=[]
    for idx,(start,end) in enumerate(zip(cuts,cuts[1:])):
        src,item=selected[idx%len(selected)]
        segment_duration=end-start
        speed=max(.5,min(2.0,float(item.get("speed",1.0))))
        max_start=max(0.0,clip_durations[src]-min(clip_durations[src],segment_duration*speed)-0.15)
        trim=max(0.0,min(max_start,float(item.get("start_seconds",rng.uniform(0,max_start) if max_start else 0))))
        effect=item.get("effect") or rng.choice(["cinematic","dramatic","vibrant","clean"])
        dest=OUT/f"edit_{idx:03}.mp4"
        vf=video_filter(effect,speed,segment_duration)
        run(["ffmpeg","-y","-stream_loop","-1","-ss",str(trim),"-i",str(src),"-t",str(segment_duration*speed),
             "-vf",vf,"-an","-c:v","libx264","-preset","medium","-crf","19",
             "-pix_fmt","yuv420p","-r","30",str(dest)])
        segments.append(dest)
    concat=OUT/"edit_list.txt"
    concat.write_text("".join("file '"+p.resolve().as_posix().replace("'","'\\''")+"'\n" for p in segments),encoding="utf-8")
    silent=OUT/"picture_only.mp4"
    run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),"-c","copy",str(silent)])
    final=OUT/"ronaldo_short.mp4"
    fade=max(0,duration-1.5)
    run(["ffmpeg","-y","-i",str(silent),"-stream_loop","-1","-i",str(music),
         "-t",str(duration),"-map","0:v:0","-map","1:a:0",
         "-af",f"volume=0.82,afade=t=in:st=0:d=0.25,afade=t=out:st={fade}:d=1.5",
         "-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",str(final)])
    print(f"Rendered {final} | {duration}s | detected {bpm:.1f} BPM | {len(segments)} beat cuts")
if __name__=="__main__": main()
