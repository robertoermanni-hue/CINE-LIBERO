"""Sonda: i film con fonte Plex ma senza collegamento diretto. Cosa trova la ricerca Plex con varianti del titolo?"""
import gzip, io, json, re, uuid
import requests

H = {"X-Plex-Product": "CineLibero", "X-Plex-Client-Identifier": str(uuid.uuid4()), "Accept": "application/json"}
rel = requests.get("https://api.github.com/repos/robertoermanni-hue/CINE-LIBERO/releases/tags/catalogo", timeout=30).json()
url = next(a["browser_download_url"] for a in rel["assets"] if a["name"] == "catalogo.json.gz")
cat = json.load(gzip.open(io.BytesIO(requests.get(url, timeout=60).content)))
todo = [t for t in cat["titles"] if any(s["platform"] == "plex" and "watch.plex.tv" not in s["url"] for s in t["sources"])]
print("senza collegamento:", len(todo))

def search(q, kind):
    r = requests.get("https://discover.provider.plex.tv/library/search", headers=H, timeout=20, params={
        "query": q, "limit": 10, "searchTypes": "tv" if kind == "tv" else "movies", "includeMetadata": 1,
        "searchProviders": "discover,plexAVOD"})
    out = []
    for b in r.json().get("MediaContainer", {}).get("SearchResults", []) or []:
        for i in b.get("SearchResult", []) or []:
            md = i.get("Metadata") or {}
            if md.get("slug"): out.append((b.get("id"), md))
    return out

first = True
for t in todo[:60]:
    qs = [t["title"], t.get("original_title")]
    ot = t.get("original_title") or ""
    if ":" in ot: qs += [ot.split(":", 1)[1].strip(), ot.split(":", 1)[0].strip()]
    seen = set()
    print(f"\n== {t['title']} ({t.get('year')}) | {ot} | {t['id']}")
    for q in dict.fromkeys(x for x in qs if x):
        for prov, md in search(q, t["kind"])[:4]:
            if md["slug"] in seen: continue
            seen.add(md["slug"])
            g = md.get("Guid") or md.get("guid")
            print(f"   [{q[:25]}] {prov} | {md.get('title')} {md.get('year')} | {md['slug']} | guid={g}")
            if first: print("   campi:", sorted(md.keys())); first = False
