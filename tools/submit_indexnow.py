#!/usr/bin/env python3
"""Envia as URLs do sitemap para o IndexNow (rodar depois que o site
estiver no ar). Uso: python3 tools/submit_indexnow.py"""
import json, re, urllib.request

BASE = "https://figurinhas-2yt.pages.dev"
KEY = "1dcc383aff916ad523b3793317be381d"

with open("sitemap.xml", encoding="utf-8") as f:
    urls = re.findall(r"<loc>([^<]+)</loc>", f.read())

payload = json.dumps({
    "host": "figurinhas-2yt.pages.dev",
    "key": KEY,
    "keyLocation": f"{BASE}/{KEY}.txt",
    "urlList": urls,
}).encode("utf-8")
req = urllib.request.Request("https://api.indexnow.org/indexnow", data=payload,
                             headers={"Content-Type": "application/json; charset=utf-8"})
with urllib.request.urlopen(req) as r:
    print("IndexNow:", r.status, f"({len(urls)} URLs)")
