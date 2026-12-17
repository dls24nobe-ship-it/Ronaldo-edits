"""Local browser-based clip editor for Ronaldo Shorts AI."""
import json, subprocess, sys
from pathlib import Path
import streamlit as st
ROOT=Path(__file__).parent
CLIPS=ROOT/"approved_clips"; MUSIC=ROOT/"assets"/"music"; OUT=ROOT/"output"
st.set_page_config(page_title="Ronaldo Shorts AI Editor",page_icon="⚽",layout="wide")
st.title("⚽ Ronaldo Shorts AI — Clip Editor")
st.caption("Local editor · beat-synced cuts · 9:16 · 1080p · rights-approved assets only")
manifest_path=ROOT/"rights_manifest.json"
if not manifest_path.exists():
    st.error("rights_manifest.json is missing. Copy rights_manifest.example.json and add approved assets.")
    st.stop()
manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
allowed={"owned","licensed","permission_granted"}
approved=[x for x in manifest.get("clips",[]) if x.get("rights_status") in allowed and (CLIPS/x.get("filename","")).is_file()]
music_items=[p for p in MUSIC.glob("*") if p.suffix.lower() in {".mp3",".wav",".m4a",".aac"}]
music_meta=manifest.get("music",{})
st.subheader("1. Timeline and footage")
names=[x["filename"] for x in approved]
selected=st.multiselect("Choose clip order (this controls the edit)",names,default=names[:min(5,len(names))])
clip_settings=[]
for i,name in enumerate(selected):
    with st.expander(f"Clip {i+1}: {name}"):
        a,b,c=st.columns(3)
        start=a.number_input("Trim start (seconds)",min_value=0.0,value=0.0,step=0.25,key=f"start_{i}")
        speed=b.select_slider("Speed",options=[0.5,0.65,0.75,0.85,1.0,1.15,1.25,1.5,1.75,2.0],value=1.0,key=f"speed_{i}")
        effect=c.selectbox("Color look",["cinematic","dramatic","vibrant","clean"],key=f"look_{i}")
        clip_settings.append({"filename":name,"start_seconds":start,"speed":speed,"effect":effect})
st.subheader("2. Music and output")
duration=st.slider("Shorts duration (seconds)",30,45,35)
look=st.selectbox("Default color grade",["cinematic","dramatic","vibrant","clean"])
if music_items:
    music_choice=st.selectbox("Music file", [p.name for p in music_items])
else:
    music_choice=None
    st.warning("No music files found in assets/music/. Add an original or licensed track.")
st.info("The renderer detects the music beat, places cuts to the beat, reframes to vertical 9:16, applies color grading, sharpening, subtle zoom and short fades.")
if st.button("🎬 Render 1080p Short",type="primary",disabled=not selected or not music_items):
    if music_choice != music_meta.get("filename"):
        st.error("The selected track must be the rights-cleared track named in rights_manifest.json. Update the manifest first.")
    elif music_meta.get("rights_status") not in allowed:
        st.error("Music is not marked rights-approved in rights_manifest.json.")
    else:
        OUT.mkdir(exist_ok=True)
        config={"duration":duration,"look":look,"clips":clip_settings}
        (OUT/"editor_job.json").write_text(json.dumps(config,indent=2),encoding="utf-8")
        with st.spinner("Analyzing beats and rendering your edit..."):
            proc=subprocess.run([sys.executable,str(ROOT/"app.py"),"--config","output/editor_job.json"],cwd=ROOT,capture_output=True,text=True)
        if proc.returncode:
            st.error("Render failed"); st.code(proc.stderr[-4000:])
        else:
            st.success(proc.stdout.strip() or "Render completed")
            video=OUT/"ronaldo_short.mp4"
            if video.exists():
                st.video(str(video))
                st.download_button("Download MP4",video.read_bytes(),file_name="ronaldo_short.mp4",mime="video/mp4")
st.caption("No automatic YouTube downloading or public publishing. Verify rights before using footage.")
