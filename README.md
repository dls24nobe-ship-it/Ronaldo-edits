# Ronaldo Shorts AI

A Ronaldo-only, YouTube-first discovery and Shorts-production project.

## What it does
- Searches for **Cristiano Ronaldo** content, with YouTube as the first-priority source.
- Searches additional sources in this order: Wikimedia Commons, Openverse, Pexels, Pixabay, and Internet Archive.
- Saves candidate metadata to `output/candidates.json` and `output/candidates.csv`.
- Renders a 30–45 second vertical 1080×1920 video from locally supplied, rights-cleared footage.
- Detects music beats and uses them to guide cut timing.
- Keeps downloading and public publishing disabled by default.

## Important: keys are added later
The project is prepared to run without placing secrets in the repository. API-key fields are blank in `.env.example`. Add keys later as local `.env` values or GitHub Actions secrets. Never commit `.env`, OAuth tokens, or client-secret files.

### Search providers
| Priority | Provider | Key required? | Notes |
|---|---|---:|---|
| 1 | YouTube Data API v3 | Yes | Search metadata only; CC filter is not proof of ownership or permission |
| 2 | Wikimedia Commons | No | Reads file pages and license metadata |
| 3 | Openverse | No | Third-party index; verify original source and license |
| 4 | Pexels | Yes | Stock footage; may not depict Ronaldo |
| 5 | Pixabay | Yes | Stock footage; may not depict Ronaldo |
| 6 | Internet Archive | No | Verify rights at the item/source level |

If a provider is unavailable or a key is missing, the other providers still run. Search order remains YouTube first.

## Desktop setup (optional)\n\n## Setup (Windows PowerShell)
1. Install Python 3.11+ and FFmpeg (including ffprobe).
2. Open this repository folder in PowerShell.
3. Run:
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```
4. Add API keys later when ready.
5. Test the project structure:
```powershell
python validate_project.py
```
6. Run discovery:
```powershell
python discover.py --limit 120
```
7. Open `output/candidates.csv` or `output/candidates.json` and review candidate rights manually.

## Clip editor (browser UI)
Install dependencies, then start the local editor:
\`\`\`powershell
streamlit run editor.py
\`\`\`
Choose approved clips, set their order, trim points, playback speed and color look, select the licensed music registered in the manifest, and render a 1080p vertical Short. The editor runs locally; it is not a hosted public website.

## Rendering
Put only footage you own or have written permission to reuse in `approved_clips/`. Put original or appropriately licensed music in `assets/music/`. Copy `rights_manifest.example.json` to `rights_manifest.json`, then fill in the exact filenames and rights details. Run:
```powershell
python app.py
```
Output: `output/ronaldo_short.mp4`.

## Rights and safety gates
Search results are leads, not reusable assets. The software does not download YouTube videos, bypass access controls, or infer permission from a Creative Commons search filter. All results start as `REVIEW_REQUIRED`. Only manually approved local clips and music listed in `rights_manifest.json` can be rendered. Do not use match broadcasts, broadcaster footage, music, or other protected media without the required rights. Editing, cropping, speed changes, and adding effects do not remove copyright.

## GitHub Actions
The workflow runs discovery on a daily schedule and can also be started manually from **Actions → Ronaldo Shorts Daily → Run workflow**. Add secrets later:
- `YOUTUBE_DATA_API_KEY`
- `PEXELS_API_KEY`
- `PIXABAY_API_KEY`

The workflow uploads the discovery report as an artifact. It does not automatically download, render from unreviewed results, or publish publicly.

## Project structure
```
.
├── .github/workflows/daily.yml
├── approved_clips/              # user-supplied, rights-cleared clips only
├── assets/music/                # licensed/original music only
├── output/                      # discovery reports and rendered video
├── discover.py                  # YouTube-first multi-source discovery
├── app.py                       # beat-aware FFmpeg renderer
├── validate_project.py          # local setup and manifest checks
├── rights_manifest.example.json
├── requirements.txt
├── .env.example
└── LICENSES_AND_RIGHTS.md
```

No API keys are needed to create or inspect the project. Keys are only needed for the providers that require them. No guarantee of monetization or copyright clearance is made.
