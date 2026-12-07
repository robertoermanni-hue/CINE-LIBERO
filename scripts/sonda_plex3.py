"""Sonda: i metadati Plex di un film danno l'id TMDB (per abbinare senza errori)?"""
import json, uuid, requests
H = {"X-Plex-Product": "CineLibero", "X-Plex-Client-Identifier": str(uuid.uuid4()), "Accept": "application/json"}
r = requests.post("https://plex.tv/api/v2/users/anonymous", headers=H, timeout=20)
tok = r.json().get("authToken") if r.ok else None
print("anonimo", r.status_code, bool(tok))
for key in ["5d7768dcf617c900201599db", "5f4096f11ae710004115ae84", "5d776d637a53e9001e759068"]:
    for base in ["https://discover.provider.plex.tv", "https://metadata.provider.plex.tv"]:
        for hh in [H, {**H, "X-Plex-Token": tok or ""}]:
            try:
                x = requests.get(f"{base}/library/metadata/{key}", headers=hh, params={"includeGuids": 1}, timeout=20)
            except Exception as e:
                print(key, base, e); continue
            print(key, base, "token" if "X-Plex-Token" in hh else "-", x.status_code)
            if x.ok:
                md = (x.json().get("MediaContainer", {}).get("Metadata") or [{}])[0]
                print("   ", md.get("title"), md.get("year"), md.get("Guid"), md.get("duration"))
