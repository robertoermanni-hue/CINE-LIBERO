"""Verifica: captions.list funziona con la sola chiave? Quanti film Mosfilm hanno tracce? Canale CG Entertainment."""
import os
import requests

KEY = os.environ["YOUTUBE_API_KEY"]
API = "https://www.googleapis.com/youtube/v3"
s = requests.Session()


def get(path, **p):
    r = s.get(f"{API}/{path}", params={**p, "key": KEY}, timeout=30)
    return r.status_code, r.json()


for handle in ["@mosfilm_eng", "@filmandclips", "@istitutoluce", "@cinetecabologna"]:
    code, ch = get("channels", part="contentDetails", forHandle=handle)
    up = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    code, pl = get("playlistItems", part="contentDetails", playlistId=up, maxResults=50)
    ids = [i["contentDetails"]["videoId"] for i in pl["items"]]
    code, vs = get("videos", part="contentDetails,snippet", id=",".join(ids))
    long = [v for v in vs["items"] if "H" in v["contentDetails"]["duration"]]
    cap = [v for v in long if v["contentDetails"].get("caption") == "true"]
    print(f"{handle}: {len(long)} video lunghi su 50, {len(cap)} con tracce del canale")
    for v in cap[:3]:
        code, c = get("captions", part="snippet", videoId=v["id"])
        langs = [(i["snippet"]["language"], i["snippet"]["trackKind"]) for i in c.get("items", [])]
        print(f"   {code} {v['snippet']['title'][:50]!r}: {langs if code == 200 else c}")

for q in ["CG Entertainment", "CG Entertainment film completi", "CG Collection film"]:
    code, r = get("search", part="snippet", q=q, type="channel", maxResults=5, regionCode="IT")
    print("cerca", q, code)
    for it in r.get("items", []):
        sn = it["snippet"]
        cid = sn["channelId"]
        code, ch = get("channels", part="snippet,statistics", id=cid)
        c = ch["items"][0]
        print("   ", cid, c["snippet"].get("customUrl"), "|", sn["channelTitle"], "| video:",
              c["statistics"].get("videoCount"), "| iscritti:", c["statistics"].get("subscriberCount"))
