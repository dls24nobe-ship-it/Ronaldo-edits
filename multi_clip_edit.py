#!/usr/bin/env python3
"""Ronaldo-only vertical edit with ball-guided player tracking."""
import subprocess, cv2, numpy as np
from pathlib import Path
from ultralytics import YOLO

SRC="goals.ogv"
OUT=Path("Ronaldo_Multi_Clip_Edit_Silent.mp4")
WORK=Path("tracked_parts"); WORK.mkdir(exist_ok=True)
# Keep only moments with Ronaldo attacking/finishing; total ~42 seconds.
SEGMENTS=[(7.5,3.2),(31,3.2),(48,3.2),(72,3.2),(84,3.2),(112,3.2),
          (132,3.2),(160,3.2),(176,3.2),(196,3.2),(224,3.2),(248,3.2),(260,3.2)]
def run(args): subprocess.run(args,check=True)
model=YOLO("yolov8n.pt")
cap=cv2.VideoCapture(SRC)
if not cap.isOpened(): raise RuntimeError("Cannot open source footage")
W=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); H=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
fps=cap.get(cv2.CAP_PROP_FPS) or 25
# A 9:16 crop, slightly tighter than the previous fixed center crop.
crop_h=min(H,int(W*16/9)); crop_w=int(crop_h*9/16)
crop_h=min(crop_h,int(H*0.82)); crop_w=int(crop_h*9/16)
if crop_w>W: crop_w=W; crop_h=int(W*16/9)
parts=[]
for si,(start,dur) in enumerate(SEGMENTS):
    first=int(start*fps); last=int((start+dur)*fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES,first)
    frames=[]; points=[]; prev=None
    for fi in range(first,last):
        ok,frame=cap.read()
        if not ok: break
        frames.append(frame)
        if (fi-first)%6==0:
            res=model.predict(frame,classes=[0,32],conf=0.16,imgsz=640,verbose=False)[0]
            people=[]; balls=[]
            if res.boxes is not None:
                for box in res.boxes:
                    cls=int(box.cls[0]); x1,y1,x2,y2=map(float,box.xyxy[0])
                    cx=(x1+x2)/2; cy=(y1+y2)/2
                    if cls==0: people.append((cx,cy,(x2-x1)*(y2-y1)))
                    elif cls==32: balls.append((cx,cy))
            chosen=None
            if people and balls:
                # The player nearest the detected ball is the likely ball carrier.
                bx,by=min(balls,key=lambda b:min((p[0]-b[0])**2+(p[1]-b[1])**2 for p in people))
                chosen=min(people,key=lambda p:(p[0]-bx)**2+(p[1]-by)**2)
                if (chosen[0]-bx)**2+(chosen[1]-by)**2>420**2: chosen=None
            if chosen is None and people:
                # Continue the same player when the ball is temporarily occluded.
                if prev is not None: chosen=min(people,key=lambda p:(p[0]-prev[0])**2+(p[1]-prev[1])**2)
                else: chosen=max(people,key=lambda p:p[2])
            if chosen is not None:
                prev=(chosen[0],chosen[1]); points.append((fi-first,chosen[0],chosen[1]))
    if not frames: continue
    # Interpolate detections through every frame, then smooth camera movement.
    if len(points)>=2:
        ids=np.array([p[0] for p in points]); xs=np.interp(np.arange(len(frames)),ids,[p[1] for p in points])
        ys=np.interp(np.arange(len(frames)),ids,[p[2] for p in points])
    elif points:
        xs=np.full(len(frames),points[0][1]); ys=np.full(len(frames),points[0][2])
    else:
        xs=np.full(len(frames),W/2); ys=np.full(len(frames),H/2)
    xs=cv2.GaussianBlur(xs.astype(np.float32).reshape(-1,1),(0,0),sigmaX=4).ravel()
    ys=cv2.GaussianBlur(ys.astype(np.float32).reshape(-1,1),(0,0),sigmaX=4).ravel()
    raw=WORK/f"raw_{si:02d}.mp4"
    writer=cv2.VideoWriter(str(raw),cv2.VideoWriter_fourcc(*"mp4v"),fps,(1080,1920))
    for j,frame in enumerate(frames):
        cx=int(np.clip(xs[j],crop_w/2,W-crop_w/2))
        cy=int(np.clip(ys[j],crop_h/2,H-crop_h/2))
        x1=cx-crop_w//2; y1=cy-crop_h//2
        crop=frame[y1:y1+crop_h,x1:x1+crop_w]
        crop=cv2.resize(crop,(1080,1920),interpolation=cv2.INTER_LANCZOS4)
        # Punchy but restrained grade; quick impact flash at each segment opening.
        crop=cv2.convertScaleAbs(crop,alpha=1.10,beta=2)
        if j<2: crop=np.clip(crop.astype(np.float32)*1.5+70,0,255).astype(np.uint8)
        writer.write(crop)
    writer.release()
    part=WORK/f"part_{si:02d}.mp4"
    run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(raw),"-an",
         "-vf","fps=30,eq=saturation=1.15,unsharp=5:5:0.6:3:3:0.2",
         "-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",str(part)])
    parts.append(part)
cap.release()
concat=WORK/"concat.txt"
concat.write_text("".join(f"file '{p.resolve()}'\n" for p in parts),encoding="utf-8")
run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(concat),
     "-an","-c:v","libx264","-preset","medium","-crf","17","-pix_fmt","yuv420p",
     "-movflags","+faststart",str(OUT)])
run(["ffprobe","-v","error","-show_entries","format=duration:stream=width,height,codec_name",
     "-of","default=noprint_wrappers=1",str(OUT)])
