"""Sonda: il nuovo abbinamento Plex sui film del catalogo ancora senza collegamento diretto."""
import gzip, io, json, sys, time
sys.path.insert(0, ".")
import requests
from redazione import plex, http
from redazione.models import Title

rel = requests.get("https://api.github.com/repos/robertoermanni-hue/CINE-LIBERO/releases/tags/catalogo", timeout=30).json()
url = next(a["browser_download_url"] for a in rel["assets"] if a["name"] == "catalogo.json.gz")
cat = json.load(gzip.open(io.BytesIO(requests.get(url, timeout=60).content)))
todo = [t for t in cat["titles"] if any(s["platform"] == "plex" and "watch.plex.tv" not in s["url"] for s in t["sources"])]
session = http.make_session()
found = 0
for d in todo:
    t = Title(id=d["id"], kind=d["kind"], title=d["title"], year=d.get("year"), directors=[], countries=[],
              runtime_min=d.get("runtime_min"), genres=[], subject="", subject_source="", original_title=d.get("original_title"))
    parts = [p.strip() for p in (t.original_title or "").split(":")[1:]]
    md = None
    for text in dict.fromkeys(x for x in (t.title, t.original_title, *parts) if x):
        md = plex._match(t, plex._search(session, text, t.kind)); time.sleep(0.3)
        if md: break
    if md:
        found += 1
        print(f"OK  {t.title} ({t.year}, {t.runtime_min}m) -> {md.get('title')} {md.get('year')} {int(md.get('duration') or 0)//60000}m | {md['slug']}")
    else:
        print(f"--  {t.title} ({t.year}) | {t.original_title}")
print("trovati", found, "su", len(todo))
