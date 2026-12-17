"""Render a 30–45 second vertical montage from locally supplied, rights-cleared footage."""
import json,random,shutil,subprocess
from pathlib import Path
import librosa,numpy as np
ROOT=Path(__file__).parent; CLIPS=ROOT/"approved_clips"; MUSIC=ROOT/"assets"/"music"; OUT=ROOT/"output"; OUT.mkdir(exist_ok=True)
def run(cmd):
 p=subprocess.run(cmd,capture_output=True,text=True)
 if p.returncode: raise RuntimeError(p.stderr[-2500:])
def main():
 for tool in ["ffmpeg","ffprobe"]:
  if not shutil.which(tool): raise RuntimeError(tool+" must be installed and on PATH")
 mf=ROOT/"rights_manifest.json"
 if not mf.exists(): raise RuntimeError("Create rights_manifest.json from rights_manifest.example.json.")
 m=json.loads(mf.read_text(encoding="utf-8"))
 approved={x["filename"] for x in m.get("clips",[]) if x.get("rights_status") in ["owned","licensed","permission_granted"]}
 clips=[CLIPS/n for n in approved if (CLIPS/n).is_file()]
 music_meta=m.get("music",{}); music=MUSIC/music_meta.get("filename","")
 if not clips: raise RuntimeError("No approved local clips in approved_clips/.")
 if music_meta.get("rights_status") not in ["owned","licensed","permission_granted"] or not music.is_file(): raise RuntimeError("Add rights-cleared music and register it in rights_manifest.json.")
 duration=random.randint(30,45); y,sr=librosa.load(str(music),sr=22050,mono=True,duration=duration)
 tempo,beats=librosa.beat.beat_track(y=y,sr=sr,units="time"); beats=[float(t) for t in beats if 1<t<duration-1]
 cuts=[0.0]
 for t in beats:
  if 2.3<=t-cuts[-1]<=6.0: cuts.append(t)
 cuts.append(float(duration)); segments=[]
 for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
  src=clips[i%len(clips)]; dest=OUT/f"part_{i:02}.mp4"
  vf="scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1,eq=contrast=1.1:saturation=1.15,zoompan=z='min(zoom+0.001,1.07)':d=1:s=1080x1920:fps=30"
  run(["ffmpeg","-y","-stream_loop","-1","-i",str(src),"-t",str(b-a),"-vf",vf,"-an","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",str(dest)])
  segments.append(dest)
 concat=OUT/"concat.txt"; concat.write_text("".join("file '"+p.resolve().as_posix()+"'\n" for p in segments))
 silent=OUT/"silent.mp4"; run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),"-c","copy",str(silent)])
 final=OUT/"ronaldo_short.mp4"
 run(["ffmpeg","-y","-i",str(silent),"-stream_loop","-1","-i",str(music),"-t",str(duration),"-map","0:v:0","-map","1:a:0","-af",f"volume=0.3,afade=t=out:st={duration-2}:d=2","-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",str(final)])
 print(f"Rendered {final}; {duration}s; detected tempo {float(np.asarray(tempo).reshape(-1)[0]):.1f} BPM")
if __name__=="__main__": main()
