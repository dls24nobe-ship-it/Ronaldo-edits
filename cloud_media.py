"""Fetch private, rights-cleared media from an S3-compatible bucket (e.g. Cloudflare R2)."""
from __future__ import annotations
import os
from pathlib import Path
import boto3
from botocore.config import Config

ROOT=Path(__file__).parent
def main():
    required=("R2_ENDPOINT_URL","R2_ACCESS_KEY_ID","R2_SECRET_ACCESS_KEY","R2_BUCKET")
    missing=[k for k in required if not os.getenv(k)]
    if missing: raise SystemExit("Private media storage is not configured; missing: "+", ".join(missing))
    s3=boto3.client("s3",endpoint_url=os.environ["R2_ENDPOINT_URL"],
        aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
        region_name="auto",config=Config(signature_version="s3v4"))
    bucket=os.environ["R2_BUCKET"]
    def fetch(key: str, dest: Path):
        dest.parent.mkdir(parents=True,exist_ok=True)
        s3.download_file(bucket,key,str(dest))
        print("Downloaded",key)
    fetch("rights_manifest.json",ROOT/"rights_manifest.json")
    count=0
    for prefix,folder in (("approved_clips/","approved_clips"),("assets/music/","assets/music")):
        pager=s3.get_paginator("list_objects_v2")
        for page in pager.paginate(Bucket=bucket,Prefix=prefix):
            for obj in page.get("Contents",[]):
                key=obj["Key"]
                rel=key[len(prefix):]
                if not rel or rel.endswith("/") or ".." in Path(rel).parts: continue
                fetch(key,ROOT/folder/rel);count+=1
    print(f"Private media sync complete: {count} files")
    if count==0: raise SystemExit("No approved clips or music found in the private media bucket.")
if __name__=="__main__": main()
