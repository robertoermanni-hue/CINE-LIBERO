"""Sonda: Plex (contenuti gratuiti) dà, senza account, l'identificativo e il link di un film cercato per titolo?"""
import json
import uuid
import requests

CID = str(uuid.uuid4())
H = {"X-Plex-Product": "CineLibero", "X-Plex-Client-Identifier": CID, "Accept": "application/json"}
r = requests.post("https://plex.tv/api/v2/users/anonymous", headers=H, timeout=20)
print("anonimo:", r.status_code, r.text[:120].replace("\n", " "))
tok = r.json().get("authToken") if r.ok else None
H2 = {**H, **({"X-Plex-Token": tok} if tok else {})}
for q, tmdb in [("Godsend", 11058), ("Il ponte di San Luis Rey", 45881), ("Coyote", 442370), ("Lo straniero", 20246)]:
    for url in ["https://discover.provider.plex.tv/library/search",
                "https://metadata.provider.plex.tv/library/search"]:
        try:
            r = requests.get(url, headers=H2, timeout=20, params={
                "query": q, "limit": 10, "searchTypes": "movies", "includeMetadata": 1,
                "searchProviders": "discover,plexAVOD"})
        except Exception as e:
            print(q, url, "errore", e); continue
        print(f"\n== {q} (tmdb {tmdb}) {url.split('/')[2]} HTTP {r.status_code}")
        if not r.ok:
            print(r.text[:200]); continue
        d = r.json()
        res = d.get("MediaContainer", {}).get("SearchResults", []) or d.get("MediaContainer", {}).get("Metadata", [])
        n = 0
        for block in res if isinstance(res, list) else []:
            for item in block.get("SearchResult", [block]):
                md = item.get("Metadata", item)
                guids = [g.get("id") for g in md.get("Guid", [])] if isinstance(md.get("Guid"), list) else md.get("guid")
                print("  ", md.get("title"), md.get("year"), "| slug:", md.get("slug"), "| key:", md.get("ratingKey") or md.get("key"),
                      "| guid:", guids, "| avail:", [a.get("platform") for a in md.get("availabilities", [])] if md.get("availabilities") else "")
                n += 1
                if n >= 4: break
            if n >= 4: break
        if n:
            print("   campi:", sorted(md.keys())[:40])
