"""Sonda archivi: per ogni canale YouTube candidato, quanti video sono film interi (>= 45 min) e visibili dall'Italia."""
import os
import re
import requests

KEY = os.environ["YOUTUBE_API_KEY"]
MINMIN = int(os.environ.get("MINMIN") or 45)
API = "https://www.googleapis.com/youtube/v3"
CANDIDATI = [c.strip() for c in os.environ.get("CANDIDATI", "").split(";") if c.strip()] or ["AAMOD Archivio Audiovisivo del Movimento Operaio", "Archivio Luce Cinecittà", "Film&Clips",
             "Mosfilm", "Rai Teche", "National Film Board of Canada", "Cineteca di Bologna",
             "Minerva Pictures", "Lenfilm", "Arte Cinema", "Videa CDE"]


def get(path, **p):
    r = requests.get(f"{API}/{path}", params={**p, "key": KEY}, timeout=30)
    r.raise_for_status()
    return r.json()


def minutes(iso):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    d, h, mi, _ = (int(x or 0) for x in m.groups())
    return d * 1440 + h * 60 + mi


for q in CANDIDATI:
    res = get("search", part="snippet", q=q, type="channel", maxResults=1).get("items", [])
    if not res:
        print(f"\n== {q}: nessun canale"); continue
    cid = res[0]["snippet"]["channelId"]
    ch = get("channels", part="snippet,statistics,contentDetails", id=cid)["items"][0]
    up = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, token = [], None
    for _ in range(4):  # ultimi 200 caricamenti
        d = get("playlistItems", part="contentDetails", playlistId=up, maxResults=50, **({"pageToken": token} if token else {}))
        ids += [i["contentDetails"]["videoId"] for i in d.get("items", [])]
        token = d.get("nextPageToken")
        if not token:
            break
    lunghi = bloccati = 0
    esempi = []
    for i in range(0, len(ids), 50):
        for v in get("videos", part="contentDetails,snippet,status", id=",".join(ids[i:i + 50])).get("items", []):
            rr = v["contentDetails"].get("regionRestriction", {})
            blocked = "IT" in rr.get("blocked", []) or ("allowed" in rr and "IT" not in rr["allowed"])
            if minutes(v["contentDetails"].get("duration")) >= MINMIN:
                if blocked:
                    bloccati += 1
                else:
                    lunghi += 1
                    if len(esempi) < 3:
                        esempi.append(v["snippet"]["title"][:60])
    st = ch["statistics"]
    print(f"\n== {q} -> «{ch['snippet']['title']}» @{ch['snippet'].get('customUrl','')} "
          f"iscritti={st.get('subscriberCount')} video={st.get('videoCount')}")
    npl = len(get("playlists", part="id", channelId=cid, maxResults=50).get("items", []))
    print(f"   su {len(ids)} recenti: {lunghi} video >= {MINMIN} min visibili in Italia, {bloccati} bloccati; playlist: {npl}+")
    for e in esempi:
        print("   es:", e)
