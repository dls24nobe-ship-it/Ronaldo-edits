"""Strict pre-render and pre-publish rights gate."""
from __future__ import annotations
import json,sys
from datetime import date
from pathlib import Path
ROOT=Path(__file__).parent
APPROVED={"owned","licensed","permission_granted"}
def validate(item,label):
    errors=[]
    name=item.get("filename")
    if name and (Path(name).name != name or name in (".", "..")):
        errors.append(f"{label}: unsafe filename {name!r}")
        name=""
    if not name: errors.append(f"{label}: missing filename")
    if item.get("rights_status") not in APPROVED: errors.append(f"{label} {name}: rights_status is not approved")
    if not item.get("rights_holder"): errors.append(f"{label} {name}: rights_holder missing")
    if item.get("rights_holder_verified") is not True: errors.append(f"{label} {name}: rights_holder_verified must be true")
    if not item.get("permission_reference"): errors.append(f"{label} {name}: permission_reference missing")
    if "YouTube" not in item.get("allowed_platforms",[]): errors.append(f"{label} {name}: YouTube is not in allowed_platforms")
    if item.get("commercial_use") is not True: errors.append(f"{label} {name}: commercial_use must be true for this auto-publishing setup")
    if item.get("modifications_allowed") is not True: errors.append(f"{label} {name}: modifications_allowed must be true")
    expiry=item.get("rights_expiry")
    if expiry:
        try:
            if date.fromisoformat(expiry)<date.today(): errors.append(f"{label} {name}: rights expired on {expiry}")
        except ValueError: errors.append(f"{label} {name}: rights_expiry must be YYYY-MM-DD")
    return errors
def main():
    path=ROOT/"rights_manifest.json"
    if not path.is_file(): raise SystemExit("rights_manifest.json is missing.")
    data=json.loads(path.read_text(encoding="utf-8"))
    clips=data.get("clips",[])
    if not clips: raise SystemExit("No rights-cleared Ronaldo clips are registered. Nothing will be published.")
    errors=[]
    for clip in clips:
        errors += validate(clip,"Clip")
        if clip.get("filename") and not (ROOT/"approved_clips"/clip["filename"]).is_file():
            errors.append(f"Clip file missing: approved_clips/{clip['filename']}")
    music=data.get("music") or {}
    errors += validate(music,"Music")
    if music.get("filename") and not (ROOT/"assets"/"music"/music["filename"]).is_file():
        errors.append(f"Music file missing: assets/music/{music['filename']}")
    if errors:
        print("\n".join("BLOCKED: "+e for e in errors));sys.exit(2)
    print(f"Rights gate passed: {len(clips)} clips + soundtrack cleared for commercial YouTube use.")
if __name__=="__main__": main()
