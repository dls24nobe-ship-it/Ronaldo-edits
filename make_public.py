"""Promote the latest rights-checked unlisted Short to public at the scheduled time."""
from __future__ import annotations
import json, os, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
import requests

ROOT = Path(__file__).parent
STATE = ROOT / "state" / "published.json"
API = "https://www.googleapis.com"


def required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise SystemExit(f"Missing GitHub secret: {name}")
    return value


def main() -> None:
    if not STATE.exists():
        raise SystemExit("No upload history found; there is no unlisted video to publish.")
    state = json.loads(STATE.read_text(encoding="utf-8"))
    pending = state.get("pending", [])
    if not pending:
        raise SystemExit("No pending unlisted Short found. Nothing was made public.")
    today_kabul = datetime.now(timezone(timedelta(hours=4, minutes=30))).date().isoformat()
    todays = [entry for entry in pending if entry.get("release_date_kabul") == today_kabul]
    if not todays:
        raise SystemExit("No unlisted Short uploaded for today in Kabul time; refusing to make an older video public.")
    item = todays[-1]

    token_response = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": required("YOUTUBE_CLIENT_ID"),
            "client_secret": required("YOUTUBE_CLIENT_SECRET"),
            "refresh_token": required("YOUTUBE_REFRESH_TOKEN"),
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    token_response.raise_for_status()
    headers = {"Authorization": "Bearer " + token_response.json()["access_token"]}

    expected_channel = required("YOUTUBE_CHANNEL_ID")
    channel = requests.get(
        API + "/youtube/v3/channels",
        params={"part": "id", "mine": "true"},
        headers=headers,
        timeout=30,
    )
    channel.raise_for_status()
    if not any(c.get("id") == expected_channel for c in channel.json().get("items", [])):
        raise SystemExit("OAuth token does not authorize configured YOUTUBE_CHANNEL_ID.")

    video_id = item["video_id"]
    current = requests.get(
        API + "/youtube/v3/videos",
        params={"part": "status,snippet", "id": video_id},
        headers=headers,
        timeout=30,
    )
    current.raise_for_status()
    videos = current.json().get("items", [])
    if not videos:
        raise SystemExit("Pending YouTube video was not found; refusing to publish.")
    if videos[0].get("status", {}).get("privacyStatus") == "public":
        print("Video is already public:", item["url"])
    else:
        body = {
            "id": video_id,
            "status": {
                "privacyStatus": "public",
                "selfDeclaredMadeForKids": videos[0].get("status", {}).get("selfDeclaredMadeForKids", False),
            },
        }
        response = requests.put(
            API + "/youtube/v3/videos",
            params={"part": "status"},
            headers={**headers, "Content-Type": "application/json"},
            json=body,
            timeout=45,
        )
        response.raise_for_status()
        print("NOW PUBLIC:", item["url"])

    item["privacy"] = "public"
    item["published_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    state.setdefault("published", []).append(item)
    state["pending"] = [entry for entry in pending if entry is not item]
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
