"""Validate the rendered Short before upload."""
from __future__ import annotations
import json,subprocess,sys
from pathlib import Path
VIDEO=Path("output/ronaldo_short.mp4")
def main():
    if not VIDEO.is_file() or VIDEO.stat().st_size<250_000:
        raise SystemExit("QUALITY FAIL: final video missing or unexpectedly small.")
    p=subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(VIDEO)],capture_output=True,text=True)
    if p.returncode: raise SystemExit("QUALITY FAIL: ffprobe could not read the output.")
    data=json.loads(p.stdout);streams=data.get("streams",[])
    v=next((s for s in streams if s.get("codec_type")=="video"),None)
    a=next((s for s in streams if s.get("codec_type")=="audio"),None)
    if not v or not a: raise SystemExit("QUALITY FAIL: video and audio streams are both required.")
    duration=float(data.get("format",{}).get("duration",0))
    width,height=int(v.get("width",0)),int(v.get("height",0))
    if not 30<=duration<=45: raise SystemExit(f"QUALITY FAIL: duration {duration:.2f}s is outside 30–45 seconds.")
    if height<=width or abs(width/height-9/16)>0.015:
        raise SystemExit(f"QUALITY FAIL: expected vertical 9:16, got {width}x{height}.")
    if height<720: raise SystemExit(f"QUALITY FAIL: resolution too low ({width}x{height}).")
    if v.get("codec_name")!="h264": raise SystemExit("QUALITY FAIL: expected H.264 video.")
    if a.get("codec_name") not in ("aac","mp3","opus"): raise SystemExit("QUALITY FAIL: unsupported audio codec.")
    print(f"QUALITY PASS: {width}x{height}, {duration:.2f}s, H.264 + {a.get('codec_name')}, {VIDEO.stat().st_size/1024/1024:.1f} MB")
if __name__=="__main__": main()
