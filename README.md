# Ronaldo Edits — Automatic Shorts Studio

A mobile-first, Ronaldo-focused Shorts system. The intended end state is scheduled discovery, rights-gated production, quality control, and automatic public upload to the owner's YouTube channel.

## Automated daily pipeline

At 17:00 Kabul time (12:30 UTC), GitHub Actions:
1. Searches YouTube first, then Wikimedia Commons, Openverse, Pexels, Pixabay, and Internet Archive.
2. Downloads only media placed in the owner's private S3-compatible media bucket (Cloudflare R2 is supported).
3. Requires a strict rights manifest before any asset can be rendered or published.
4. Renders a 30–45 second vertical Short using FFmpeg and beat analysis.
5. Checks duration, 9:16 aspect ratio, video/audio streams, codecs, and minimum resolution.
6. Uploads the checked video as a public YouTube Short using the authorized channel's OAuth credentials.
7. Saves the published video ID and URL to `state/published.json` to avoid publishing the same file twice.

If credentials or a rights-cleared media bundle are missing, the production job safely skips or stops. It never substitutes unlicensed footage.

## One-time setup required before unattended operation

A truly unattended system still needs initial authorization and a legal media supply. These cannot safely be invented or bypassed.

### 1. Private media bucket

Create an S3-compatible bucket (for example Cloudflare R2) and upload:
```
rights_manifest.json
approved_clips/
  ronaldo_clip_01.mp4
assets/music/
  licensed_track.mp3
```
Use only video/audio you own or have explicit permission to use on YouTube, including commercial use and edits. The YouTube Creative Commons search filter is not proof that the uploader owns the broadcast footage.

The manifest format is documented in `rights_manifest.example.json`. For every clip and the music track, provide:
- `rights_status`: `owned`, `licensed`, or `permission_granted`
- `rights_holder` and `rights_holder_verified: true`
- `permission_reference`: a URL or reference to written permission/license evidence
- `allowed_platforms` containing `YouTube`
- `commercial_use: true` and `modifications_allowed: true`
- Optional `rights_expiry` in YYYY-MM-DD format and `attribution`

The automated gate is deliberately strict. If any required proof is absent or expired, no video is published.

### 2. YouTube upload authorization

Create a Google Cloud project, enable YouTube Data API v3, configure OAuth consent and an OAuth client, then authorize the YouTube channel with upload scope. Store the OAuth refresh token only as a GitHub Actions secret. Do not commit it or send it in chat.

### 3. GitHub Actions secrets

Add these in repository Settings → Secrets and variables → Actions:

| Secret | Purpose |
|---|---|
| `R2_ENDPOINT_URL` | Private bucket endpoint |
| `R2_ACCESS_KEY_ID` | Bucket access key |
| `R2_SECRET_ACCESS_KEY` | Bucket secret |
| `R2_BUCKET` | Bucket name |
| `YOUTUBE_CLIENT_ID` | Google OAuth client ID |
| `YOUTUBE_CLIENT_SECRET` | Google OAuth client secret |
| `YOUTUBE_REFRESH_TOKEN` | Authorized channel refresh token |
| `YOUTUBE_CHANNEL_ID` | Exact channel ID to protect against uploading to the wrong channel |
| `YOUTUBE_DATA_API_KEY` | Search API key (optional for discovery) |
| `PEXELS_API_KEY`, `PIXABAY_API_KEY` | Optional discovery providers |

Never paste secrets into public files, commits, or chat. The upload token is checked against `YOUTUBE_CHANNEL_ID` before upload.

## Mobile app

The installable mobile web app is in `index.html`, `app.js`, and `styles.css`. GitHub Pages deployment is configured in `.github/workflows/pages.yml`. On iPhone, open the Pages URL in Safari and choose Share → Add to Home Screen. On Android, use the browser menu → Install app.

The mobile studio is a manual editor/preview. The scheduled production pipeline runs in GitHub Actions and does not require the phone to remain open or online.

## Local development

Install Python 3.11+, FFmpeg and ffprobe:
```bash
pip install -r requirements.txt
python discover.py --limit 120
python rights_gate.py
python app.py
python quality_check.py
```

The optional Streamlit editor can be started with `streamlit run editor.py`.

## Safety and limitations

- Discovery is not permission. A provider's license may not clear broadcast footage, third-party music, logos, or a recognizable person's image.
- YouTube video search results are metadata only; this project does not scrape or download YouTube videos.
- If the private bucket has no cleared Ronaldo footage, the system will not manufacture a Ronaldo edit from generic stock or publish an unrelated video.
- GitHub Actions is a scheduled cloud runner, not a permanent video server. Large assets should stay in private object storage.
- Public publishing can be disabled by removing the YouTube OAuth secrets.
- The project cannot guarantee views, monetization, or copyright clearance.

## Repository structure

```
.github/workflows/daily.yml   # daily discover → rights gate → render → QC → publish
.github/workflows/pages.yml   # mobile app deployment
discover.py                   # multi-source discovery
cloud_media.py                # private media bucket sync
rights_gate.py                # strict automated rights checks
app.py                        # beat-aware FFmpeg renderer
quality_check.py              # pre-upload QC
publish.py                    # YouTube OAuth upload
rights_manifest.example.json  # manifest template
publish_config.example.json   # title/description template
state/published.json          # successful upload history (created at runtime)
```
