"""Upload one quality-checked, rights-cleared Short to the authorized YouTube channel."""
from __future__ import annotations
import hashlib,json,os,sys,time,subprocess
from datetime import datetime, timezone, timedelta
from pathlib import Path
import requests
ROOT=Path(__file__).parent
VIDEO=ROOT/"output"/"ronaldo_short.mp4"
STATE=ROOT/"state"/"published.json"
API="https://www.googleapis.com"
def required(name):
    value=os.getenv(name)
    if not value: raise SystemExit(f"Missing GitHub secret: {name}")
    return value
def main():
    privacy = sys.argv[1] if len(sys.argv) > 1 else "unlisted"
    if privacy not in {"unlisted", "private", "public"}:
        raise SystemExit("Privacy must be unlisted, private, or public.")
    subprocess.run([sys.executable,"rights_gate.py"],check=True)
    subprocess.run([sys.executable,"quality_check.py"],check=True)
    client_id=required("YOUTUBE_CLIENT_ID")
    client_secret=required("YOUTUBE_CLIENT_SECRET")
    refresh_token=required("YOUTUBE_REFRESH_TOKEN")
    expected_channel=required("YOUTUBE_CHANNEL_ID")
    if not VIDEO.is_file(): raise SystemExit("No rendered video found.")
    token_response=requests.post("https://oauth2.googleapis.com/token",data={
        "client_id":client_id,"client_secret":client_secret,
        "refresh_token":refresh_token,"grant_type":"refresh_token"},timeout=30)
    token_response.raise_for_status()
    token=token_response.json()["access_token"]
    headers={"Authorization":"Bearer "+token}
    channel=requests.get(API+"/youtube/v3/channels",params={"part":"id,snippet","mine":"true"},headers=headers,timeout=30)
    channel.raise_for_status()
    channels=channel.json().get("items",[])
    if not any(c.get("id")==expected_channel for c in channels):
        raise SystemExit("OAuth token does not authorize the configured YOUTUBE_CHANNEL_ID. Upload blocked.")
    digest=hashlib.sha256(VIDEO.read_bytes()).hexdigest()
    state=json.loads(STATE.read_text()) if STATE.exists() else {"published":[]}
    state.setdefault("pending", [])
    if any(x.get("sha256")==digest for x in state["published"] + state["pending"]):
        print("This exact video is already uploaded or published. Skipping duplicate upload.")
        return
    rights=json.loads((ROOT/"rights_manifest.json").read_text(encoding="utf-8"))
    credits=[]
    for item in rights.get("clips",[])+[rights.get("music",{})]:
        text=item.get("attribution")
        if text and text not in credits: credits.append(text)
    config_path=ROOT/"publish_config.json"
    cfg=json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
    title=(cfg.get("title") or "Cristiano Ronaldo — Unforgettable Moment #shorts").replace("{date}",time.strftime("%Y-%m-%d",time.gmtime()))[:100]
    description=cfg.get("description") or "Cristiano Ronaldo edit.\n\n#Ronaldo #CristianoRonaldo #Shorts"
    if credits: description+="\n\nCredits:\n"+"\n".join(credits)
    description+="\n\n<!-- ronaldo-edits-sha256:"+digest+" -->"
    metadata={"snippet":{"title":title,"description":description,"categoryId":"17","tags":["Cristiano Ronaldo","Ronaldo","football","soccer","shorts"]},
              "status":{"privacyStatus":privacy,"selfDeclaredMadeForKids":False}}
    size=VIDEO.stat().st_size
    start=requests.post(API+"/upload/youtube/v3/videos",params={"uploadType":"resumable","part":"snippet,status"},
        headers={**headers,"Content-Type":"application/json; charset=UTF-8",
                 "X-Upload-Content-Length":str(size),"X-Upload-Content-Type":"video/mp4"},
        json=metadata,timeout=45)
    start.raise_for_status()
    upload_url=start.headers.get("Location")
    if not upload_url: raise SystemExit("YouTube did not return a resumable upload URL.")
    with VIDEO.open("rb") as f:
        uploaded=requests.put(upload_url,data=f,headers={"Content-Type":"video/mp4","Content-Length":str(size)},timeout=(45,900))
    uploaded.raise_for_status()
    result=uploaded.json();video_id=result.get("id")
    if not video_id: raise SystemExit("YouTube upload response did not contain a video ID.")
    record={"sha256":digest,"video_id":video_id,"url":"https://youtube.com/shorts/"+video_id,"uploaded_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"release_date_kabul":datetime.now(timezone(timedelta(hours=4, minutes=30))).date().isoformat(),"title":title,"privacy":privacy}
    if privacy == "public":
        record["published_at"]=record["uploaded_at"]
        state.setdefault("published",[]).append(record)
    else:
        state.setdefault("pending",[]).append(record)
    STATE.parent.mkdir(parents=True,exist_ok=True)
    STATE.write_text(json.dumps(state,indent=2,ensure_ascii=False),encoding="utf-8")
    print(privacy.upper()+":", "https://youtube.com/shorts/"+video_id)
if __name__=="__main__": main()
