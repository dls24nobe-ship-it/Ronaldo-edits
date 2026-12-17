# RONALDO EDITS — Ronaldo Shorts AI

Daily production toolkit for **Cristiano Ronaldo only**.

## Defaults
- One Short per day; 30–45 seconds.
- 9:16 vertical, 1080×1920, 30 fps.
- Discovery priority: **YouTube first**, then Wikimedia Commons, Pexels, Pixabay, and Internet Archive.
- Cinematic montage with music beat analysis, beat-aligned cuts, speed changes, zooms, color grade, impact flashes and audio fade.
- Search is not a reuse license. The project does not bypass YouTube restrictions or download random YouTube videos.

## Sources and rights
1. YouTube Data API searches Ronaldo-related clips first. The API's Creative Commons filter is only a discovery signal; it does not prove that the uploader owns match footage or audio.
2. Wikimedia Commons search returns file pages and license metadata. Verify the file page and attribution requirements.
3. Pexels and Pixabay require their respective API keys. Review each asset's current license and restrictions.
4. Internet Archive search is supplementary. A record's presence there does not prove public-domain status; inspect its rights metadata and source.

Only files placed in `approved_clips/` with a corresponding `rights_manifest.json` entry can be rendered. Music must also be original or licensed for the intended YouTube use. Editing, cropping, slow motion, or adding music does not remove copyright.

## Install (Windows PowerShell)
Install Python 3.11+ and FFmpeg (including ffprobe), then:
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```
Fill in API keys in `.env`. Then:
```powershell
python discover.py
python app.py --no-upload
```

## API keys
- `YOUTUBE_DATA_API_KEY`: Google Cloud → enable YouTube Data API v3 → create API key.
- `PEXELS_API_KEY`: Pexels API.
- `PIXABAY_API_KEY`: Pixabay API.
Wikimedia Commons and Internet Archive discovery do not require keys.

## GitHub Actions
Add the three API keys as Actions secrets. Run **Actions → Ronaldo Shorts Daily → Run workflow** for a test. Scheduled run: 12:30 UTC (17:00 Kabul). GitHub may delay scheduled jobs.

The daily workflow searches sources and saves a JSON report. Rendering is performed only after rights-cleared media and licensed music are supplied. Automatic public publishing is intentionally disabled until OAuth and a reviewed upload workflow are configured.

## Folder workflow
- `approved_clips/`: only footage you own or have permission to reuse.
- `assets/music/`: original or licensed music.
- `rights_manifest.json`: exact clip and music rights records; start from `rights_manifest.example.json`.
- `output/`: rendered MP4 and discovery report.

## Notes
No guarantee of monetization, copyright clearance, or uninterrupted GitHub schedule. Never commit API keys, OAuth tokens, or private credentials.
