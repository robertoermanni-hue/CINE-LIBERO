"""Sonda (solo diagnostica): JustWatch restituisce l'indirizzo della pagina del film su ogni piattaforma?"""
import json
import requests

GQL = "https://apis.justwatch.com/graphql"
H = {"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"}
Q = """
query Cerca($country: Country!, $language: Language!, $first: Int!, $filter: TitleFilter) {
  popularTitles(country: $country, first: $first, filter: $filter) {
    edges { node {
      objectType
      content(country: $country, language: $language) { title originalReleaseYear externalIds { tmdbId } }
      offers(country: $country, platform: WEB) {
        monetizationType standardWebURL
        package { clearName packageId technicalName }
      }
    } }
  }
}"""
DEEP = """
query Cerca($country: Country!, $language: Language!, $first: Int!, $filter: TitleFilter) {
  popularTitles(country: $country, first: $first, filter: $filter) {
    edges { node { content(country: $country, language: $language) { title }
      offers(country: $country, platform: ANDROID_TV) { monetizationType standardWebURL deeplinkURL(platform: ANDROID_TV) package { clearName } }
    } }
  }
}"""
for q in ["Papà scatenato", "Stonehearst Asylum", "Il ponte di San Luis Rey", "Coyote", "L'uomo del labirinto",
          "La famiglia Fang", "Atlas UFO Robot", "Indagine su un cittadino al di sopra di ogni sospetto"]:
    body = {"query": Q, "variables": {"country": "IT", "language": "it", "first": 3, "filter": {"searchQuery": q}}}
    r = requests.post(GQL, headers=H, data=json.dumps(body), timeout=20)
    print(f"\n== {q}  HTTP {r.status_code}")
    try:
        d = r.json()
    except Exception:
        print(r.text[:300]); continue
    if "errors" in d:
        print("  errori:", json.dumps(d["errors"])[:400])
    for e in (d.get("data") or {}).get("popularTitles", {}).get("edges", [])[:2]:
        n = e["node"]; c = n["content"]
        print(f"  {c['title']} ({c['originalReleaseYear']}) tmdb={c['externalIds']['tmdbId']}")
        for o in n["offers"]:
            if o["monetizationType"] in ("FREE", "ADS"):
                print(f"    {o['monetizationType']:5} {o['package']['clearName']:20} {o['standardWebURL']}")
print("\n== prova deeplink ANDROID_TV")
body = {"query": DEEP, "variables": {"country": "IT", "language": "it", "first": 1, "filter": {"searchQuery": "Papà scatenato"}}}
r = requests.post(GQL, headers=H, data=json.dumps(body), timeout=20)
print(r.status_code, r.text[:1500])
