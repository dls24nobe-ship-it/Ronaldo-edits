"""Basic local preflight checks; does not require API keys."""
import json, shutil, sys
from pathlib import Path
ROOT=Path(__file__).parent
errors=[]; warnings=[]
for tool in ("ffmpeg","ffprobe"):
    if not shutil.which(tool): errors.append(f"{tool} not found on PATH")
for folder in ("approved_clips","assets/music","output"):
    p=ROOT/folder
    if not p.exists(): warnings.append(f"Missing folder: {folder} (will be created when needed)")
manifest=ROOT/"rights_manifest.json"
if manifest.exists():
    try:
        data=json.loads(manifest.read_text(encoding="utf-8"))
        for clip in data.get("clips",[]):
            name=clip.get("filename","")
            if not name: errors.append("A clip entry has no filename")
            elif not (ROOT/"approved_clips"/name).is_file(): warnings.append(f"Clip not found: approved_clips/{name}")
            if clip.get("rights_status") not in ("owned","licensed","permission_granted"):
                errors.append(f"Clip is not approved for rendering: {name}")
        music=data.get("music",{})
        if music:
            name=music.get("filename","")
            if name and not (ROOT/"assets/music"/name).is_file(): warnings.append(f"Music file not found: assets/music/{name}")
            if music.get("rights_status") not in ("owned","licensed","permission_granted"):
                errors.append("Music rights_status must be owned, licensed, or permission_granted")
    except Exception as exc: errors.append(f"Invalid rights_manifest.json: {exc}")
else:
    warnings.append("rights_manifest.json not created yet; copy rights_manifest.example.json when you have cleared media")
env=ROOT/".env"
if not env.exists(): warnings.append(".env not created; API keys can be added later")
print("Ronaldo Shorts AI preflight")
for item in warnings: print("WARNING:",item)
for item in errors: print("ERROR:",item)
if errors: sys.exit(1)
print("Preflight passed. Missing optional API keys do not prevent no-key sources from being searched.")
