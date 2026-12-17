"""Ronaldo-first multi-source media discovery. Search only; never downloads media."""
import argparse,csv,json,os,re
from pathlib import Path
from datetime import datetime,timezone
import requests
from dotenv import load_dotenv
load_dotenv()
OUT=Path("output"); OUT.mkdir(exist_ok=True)
HEAD={"User-Agent":"RonaldoEditsResearch/1.0 (review licenses before reuse)"}
QUERIES=['"Cristiano Ronaldo" goals','"Cristiano Ronaldo" skills dribbling','"Cristiano Ronaldo" free kick bicycle kick','"Cristiano Ronaldo" Portugal celebration','"Cristiano Ronaldo" Real Madrid Manchester United Juventus Al Nassr']

def get(url,params=None,headers=None):
 r=requests.get(url,params=params,headers=headers or HEAD,timeout=30); r.raise_for_status(); return r.json()
def youtube():
 key=os.getenv("YOUTUBE_DATA_API_KEY")
 if not key: print("YouTube skipped: missing YOUTUBE_DATA_API_KEY"); return []
 out=[]
 for q in QUERIES:
  d=get("https://www.googleapis.com/youtube/v3/search",{"key":key,"part":"snippet","q":q,"type":"video","maxResults":10,"order":"relevance","safeSearch":"strict","videoLicense":"creativeCommon"})
  for x in d.get("items",[]):
   vid=x.get("id",{}).get("videoId")
   if not vid: continue
   s=x.get("snippet",{})
   out.append(dict(provider="YouTube",priority=1,id=vid,title=s.get("title"),creator=s.get("channelTitle"),url="https://www.youtube.com/watch?v="+vid,license="Uploader-declared CC filter result",license_url="https://www.youtube.com/t/creative_commons",rights_status="REVIEW_REQUIRED",download_by_tool=False,notes="No download. Verify uploader owns every included image/audio and permits reuse."))
 print("YouTube candidates:",len(out)); return out
def commons():
 out=[]
 for q in ["Cristiano Ronaldo filetype:video","Ronaldo Portugal filetype:video"]:
  d=get("https://commons.wikimedia.org/w/api.php",{"action":"query","format":"json","generator":"search","gsrnamespace":6,"gsrsearch":q,"gsrlimit":20,"prop":"imageinfo","iiprop":"url|extmetadata"})
  for p in d.get("query",{}).get("pages",{}).values():
   ii=(p.get("imageinfo") or [{}])[0]; m=ii.get("extmetadata",{})
   val=lambda k: re.sub("<[^>]+>","",m.get(k,{}).get("value","")) if isinstance(m.get(k),dict) else ""
   title=p.get("title","")
   out.append(dict(provider="Wikimedia Commons",priority=2,id=str(p.get("pageid")),title=title,creator=val("Artist"),url="https://commons.wikimedia.org/wiki/"+title.replace(" ","_"),media_url=ii.get("url"),license=val("LicenseShortName"),license_url=val("LicenseUrl"),rights_status="REVIEW_REQUIRED",download_by_tool=False,notes="Review file page, attribution and any personality/event rights."))
 print("Commons candidates:",len(out)); return out
def pexels():
 key=os.getenv("PEXELS_API_KEY")
 if not key: print("Pexels skipped: missing PEXELS_API_KEY"); return []
 out=[]
 for q in ["Cristiano Ronaldo football","football stadium soccer skills"]:
  d=get("https://api.pexels.com/videos/search",{"query":q,"per_page":15,"orientation":"portrait"},{"Authorization":key})
  for v in d.get("videos",[]):
   out.append(dict(provider="Pexels",priority=3,id=str(v["id"]),title=q,creator=v.get("user",{}).get("name"),url=v.get("url"),license="Pexels License",license_url="https://www.pexels.com/license/",rights_status="REVIEW_REQUIRED",download_by_tool=False,notes="Check license and whether clip is genuinely Ronaldo footage."))
 print("Pexels candidates:",len(out)); return out
def pixabay():
 key=os.getenv("PIXABAY_API_KEY")
 if not key: print("Pixabay skipped: missing PIXABAY_API_KEY"); return []
 out=[]
 for q in ["cristiano ronaldo football","soccer football skills"]:
  d=get("https://pixabay.com/api/videos/",{"key":key,"q":q,"per_page":15,"safesearch":"true"})
  for v in d.get("hits",[]):
   out.append(dict(provider="Pixabay",priority=4,id=str(v["id"]),title=q,creator=v.get("user"),url=f'https://pixabay.com/videos/id-{v["id"]}/',license="Pixabay Content License",license_url="https://pixabay.com/service/license-summary/",rights_status="REVIEW_REQUIRED",download_by_tool=False,notes="Check current license and recognizable-person/event rights."))
 print("Pixabay candidates:",len(out)); return out
def archive():
 out=[]
 for q in ["Cristiano Ronaldo","Ronaldo football"]:
  d=get("https://archive.org/advancedsearch.php",{"q":q+" AND mediatype:(movies)","fl[]":["identifier","title","creator","licenseurl"],"rows":15,"page":1,"output":"json"})
  for x in d.get("response",{}).get("docs",[]):
   ident=x.get("identifier")
   if ident: out.append(dict(provider="Internet Archive",priority=5,id=ident,title=x.get("title"),creator=x.get("creator"),url="https://archive.org/details/"+ident,license=x.get("licenseurl","Not specified"),license_url=x.get("licenseurl",""),rights_status="REVIEW_REQUIRED",download_by_tool=False,notes="Archive hosting is not proof of public domain; verify rights and uploader authority."))
 print("Internet Archive candidates:",len(out)); return out
def main():
 ap=argparse.ArgumentParser(); ap.add_argument("--limit",type=int,default=80); args=ap.parse_args()
 items=youtube()+commons()+pexels()+pixabay()+archive()
 seen=set(); clean=[]
 for x in items:
  k=(x["provider"],x["id"])
  if k not in seen: seen.add(k); x["discovered_at"]=datetime.now(timezone.utc).isoformat(); clean.append(x)
 clean.sort(key=lambda x:x["priority"]); clean=clean[:args.limit]
 (OUT/"candidates.json").write_text(json.dumps(clean,ensure_ascii=False,indent=2),encoding="utf-8")
 with (OUT/"candidates.csv").open("w",newline="",encoding="utf-8-sig") as f:
  cols=["provider","priority","title","creator","url","license","license_url","rights_status"]; w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows({k:x.get(k,"") for k in cols} for x in clean)
 print("Saved",len(clean),"results. YouTube results are prioritized; all candidates require rights review.")
if __name__=="__main__": main()
