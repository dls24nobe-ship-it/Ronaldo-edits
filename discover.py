"""Ronaldo-first multi-source discovery. Metadata only; never downloads media."""
from __future__ import annotations
import argparse, csv, json, os, re, time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
import requests
from dotenv import load_dotenv

load_dotenv()
OUT = Path("output")
OUT.mkdir(exist_ok=True)
HEADERS = {"User-Agent": "RonaldoShortsAI/1.0 (rights-review required)"}
TIMEOUT = 25
QUERIES = [
    '"Cristiano Ronaldo" goals',
    '"Cristiano Ronaldo" skills dribbling',
    '"Cristiano Ronaldo" free kick header',
    '"Cristiano Ronaldo" Portugal celebration',
    '"Cristiano Ronaldo" Real Madrid Manchester United Juventus Al Nassr',
]
def request_json(url, params=None, headers=None):
    response = requests.get(url, params=params, headers=headers or HEADERS, timeout=TIMEOUT)
    response.raise_for_status()
    return response.json()

def youtube():
    key = os.getenv("YOUTUBE_DATA_API_KEY")
    if not key:
        print("YouTube: skipped (YOUTUBE_DATA_API_KEY not configured yet)")
        return []
    results = []
    for query in QUERIES:
        try:
            data = request_json("https://www.googleapis.com/youtube/v3/search", {
                "key": key, "part": "snippet", "q": query, "type": "video",
                "maxResults": 10, "order": "relevance", "safeSearch": "strict",
                "videoLicense": "creativeCommon",
            })
            for item in data.get("items", []):
                video_id = item.get("id", {}).get("videoId")
                if not video_id: continue
                snippet = item.get("snippet", {})
                results.append({
                    "provider": "YouTube", "priority": 1, "id": video_id,
                    "title": snippet.get("title"), "creator": snippet.get("channelTitle"),
                    "published_at": snippet.get("publishedAt"),
                    "url": f"https://www.youtube.com/watch?v={video_id}",
                    "license": "Creative Commons filter result (not verified)",
                    "license_url": "https://www.youtube.com/t/creative_commons",
                    "rights_status": "REVIEW_REQUIRED", "download_by_tool": False,
                    "notes": "Search metadata only. Confirm uploader owns all footage/audio and grants reuse rights.",
                })
        except Exception as exc:
            print(f"YouTube query failed: {exc}")
    print("YouTube candidates:", len(results))
    return results

def commons():
    results = []
    for query in ['"Cristiano Ronaldo"', '"Ronaldo" football Portugal']:
        try:
            data = request_json("https://commons.wikimedia.org/w/api.php", {
                "action":"query", "format":"json", "generator":"search", "gsrnamespace":6,
                "gsrsearch":query, "gsrlimit":25, "prop":"imageinfo",
                "iiprop":"url|extmetadata",
            })
            for page in data.get("query", {}).get("pages", {}).values():
                info = (page.get("imageinfo") or [{}])[0]
                meta = info.get("extmetadata", {})
                def value(field):
                    raw = meta.get(field, {})
                    return re.sub(r"<[^>]+>", "", raw.get("value", "")) if isinstance(raw, dict) else ""
                title = page.get("title", "")
                results.append({
                    "provider":"Wikimedia Commons", "priority":2, "id":str(page.get("pageid")),
                    "title":title, "creator":value("Artist"),
                    "url":"https://commons.wikimedia.org/wiki/" + title.replace(" ", "_"),
                    "media_url":info.get("url"), "license":value("LicenseShortName"),
                    "license_url":value("LicenseUrl"), "rights_status":"REVIEW_REQUIRED",
                    "download_by_tool":False,
                    "notes":"Check file page, attribution, commercial-use terms and personality/event rights.",
                })
        except Exception as exc: print("Wikimedia Commons failed:", exc)
    print("Wikimedia Commons candidates:", len(results))
    return results

def openverse():
    results = []
    for query in ["Cristiano Ronaldo", "Ronaldo football Portugal"]:
        try:
            data = request_json("https://api.openverse.org/v1/images/", {
                "q":query, "page_size":20, "license":"cc0,by,by-sa",
            })
            for item in data.get("results", []):
                results.append({
                    "provider":"Openverse", "priority":3, "id":item.get("id"),
                    "title":item.get("title"), "creator":item.get("creator"),
                    "url":item.get("foreign_landing_url") or item.get("url"),
                    "media_url":item.get("url"), "license":item.get("license"),
                    "license_url":item.get("license_url"), "rights_status":"REVIEW_REQUIRED",
                    "download_by_tool":False,
                    "notes":"Openverse indexes third-party media. Verify original source, license, attribution and recognizable-person rights.",
                })
        except Exception as exc: print("Openverse failed:", exc)
    print("Openverse candidates:", len(results))
    return results

def pexels():
    key = os.getenv("PEXELS_API_KEY")
    if not key:
        print("Pexels: skipped (PEXELS_API_KEY not configured yet)")
        return []
    results=[]
    for query in ["Cristiano Ronaldo football", "football stadium soccer skills"]:
        try:
            data=request_json("https://api.pexels.com/videos/search",
                {"query":query,"per_page":15,"orientation":"portrait"},{"Authorization":key})
            for item in data.get("videos", []):
                results.append({
                    "provider":"Pexels","priority":4,"id":str(item["id"]),
                    "title":query,"creator":item.get("user",{}).get("name"),
                    "url":item.get("url"),"license":"Pexels License",
                    "license_url":"https://www.pexels.com/license/",
                    "rights_status":"REVIEW_REQUIRED","download_by_tool":False,
                    "notes":"Stock football visuals may not depict Ronaldo. Check current license and likeness/event rights.",
                })
        except Exception as exc: print("Pexels failed:", exc)
    print("Pexels candidates:",len(results))
    return results

def pixabay():
    key=os.getenv("PIXABAY_API_KEY")
    if not key:
        print("Pixabay: skipped (PIXABAY_API_KEY not configured yet)")
        return []
    results=[]
    for query in ["cristiano ronaldo football","soccer football skills"]:
        try:
            data=request_json("https://pixabay.com/api/videos/",
                {"key":key,"q":query,"per_page":15,"safesearch":"true"})
            for item in data.get("hits", []):
                results.append({
                    "provider":"Pixabay","priority":5,"id":str(item["id"]),
                    "title":query,"creator":item.get("user"),
                    "url":f'https://pixabay.com/videos/id-{item["id"]}/',
                    "license":"Pixabay Content License",
                    "license_url":"https://pixabay.com/service/license-summary/",
                    "rights_status":"REVIEW_REQUIRED","download_by_tool":False,
                    "notes":"Check current license, source and recognizable-person/event rights.",
                })
        except Exception as exc: print("Pixabay failed:",exc)
    print("Pixabay candidates:",len(results))
    return results

def archive():
    results=[]
    for query in ['"Cristiano Ronaldo"','"Ronaldo" AND football']:
        try:
            data=request_json("https://archive.org/advancedsearch.php",{
                "q":query+" AND mediatype:(movies)",
                "fl[]":["identifier","title","creator","licenseurl"],
                "rows":20,"page":1,"output":"json",
            })
            for item in data.get("response",{}).get("docs",[]):
                ident=item.get("identifier")
                if ident:
                    results.append({
                        "provider":"Internet Archive","priority":6,"id":ident,
                        "title":item.get("title"),"creator":item.get("creator"),
                        "url":"https://archive.org/details/"+ident,
                        "license":item.get("licenseurl") or "Not specified",
                        "license_url":item.get("licenseurl") or "",
                        "rights_status":"REVIEW_REQUIRED","download_by_tool":False,
                        "notes":"Hosting is not proof of public domain or permission. Verify rights metadata and uploader authority.",
                    })
        except Exception as exc: print("Internet Archive failed:",exc)
    print("Internet Archive candidates:",len(results))
    return results

def main():
    parser=argparse.ArgumentParser(description="Search Ronaldo-related media across sources.")
    parser.add_argument("--limit",type=int,default=120)
    args=parser.parse_args()
    # Strict source order: YouTube first, then other providers.
    providers: list[Callable[[],list]]=[youtube,commons,openverse,pexels,pixabay,archive]
    all_items=[]
    for provider in providers:
        try: all_items.extend(provider())
        except Exception as exc: print(f"Provider {provider.__name__} failed safely: {exc}")
    seen=set(); clean=[]
    for item in all_items:
        key=(item.get("provider"),item.get("id") or item.get("url"))
        if key in seen: continue
        seen.add(key)
        item["discovered_at"]=datetime.now(timezone.utc).isoformat()
        clean.append(item)
    clean.sort(key=lambda item:item.get("priority",99))
    clean=clean[:max(1,args.limit)]
    (OUT/"candidates.json").write_text(json.dumps({
        "generated_at":datetime.now(timezone.utc).isoformat(),
        "search_priority":["YouTube","Wikimedia Commons","Openverse","Pexels","Pixabay","Internet Archive"],
        "count":len(clean),"rights_policy":"All results require manual rights review.",
        "results":clean,
    },ensure_ascii=False,indent=2),encoding="utf-8")
    columns=["provider","priority","title","creator","url","license","license_url","rights_status","notes"]
    with (OUT/"candidates.csv").open("w",newline="",encoding="utf-8-sig") as file:
        writer=csv.DictWriter(file,fieldnames=columns); writer.writeheader()
        writer.writerows({key:item.get(key,"") for key in columns} for item in clean)
    print(f"Saved {len(clean)} candidates to output/candidates.json and .csv")
    print("Reminder: discovery is not permission. No source is auto-downloaded or auto-published.")
if __name__=="__main__": main()
