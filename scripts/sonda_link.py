"""Sonda (solo diagnostica): le pagine "dove vederlo" di TMDB contengono i link alle pagine dei film sulle piattaforme?"""
import re
import sys
from urllib.parse import parse_qs, unquote, urlparse

import requests

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "it-IT,it;q=0.9"}
IDS = sys.argv[1:] or ["movie/829051", "movie/207933", "movie/45881", "movie/442370", "movie/602545",
                       "movie/291264", "movie/20246", "tv/86604", "movie/21256"]

for tid in IDS:
    url = f"https://www.themoviedb.org/{tid}/watch?locale=IT"
    r = requests.get(url, headers=UA, timeout=20)
    print(f"\n== {tid} HTTP {r.status_code} {len(r.text)} byte")
    links = re.findall(r'<a[^>]+href="(https://click\.justwatch\.com/[^"]+)"[^>]*title="([^"]*)"', r.text)
    if not links:
        links = [(h, "") for h in re.findall(r'href="(https://click\.justwatch\.com/[^"]+)"', r.text)]
    for href, title in links[:12]:
        q = parse_qs(urlparse(href.replace("&amp;", "&")).query)
        target = unquote(q.get("r", [""])[0])
        print(f"  {title[:60]!r} -> {target[:160]}")
    if not links:
        print("  nessun link click.justwatch; estratto:", re.findall(r"ott_provider[^<]{0,200}", r.text)[:2])
