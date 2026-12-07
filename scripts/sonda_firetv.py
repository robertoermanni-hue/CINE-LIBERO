"""Sonda: JustWatch fornisce collegamenti diretti specifici per Fire TV (e per altre piattaforme TV)?"""
import json
import requests

GQL = "https://apis.justwatch.com/graphql"
H = {"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"}

def post(q, v):
    r = requests.post(GQL, headers=H, data=json.dumps({"query": q, "variables": v}), timeout=30)
    return r.status_code, r.json()

# 1) quali valori ammette l'enum Platform?
st, d = post('query { __type(name: "Platform") { enumValues { name } } }', {})
print("Platform enum:", st, [e["name"] for e in (d.get("data") or {}).get("__type", {}).get("enumValues", [])] or d.get("errors"))

Q = """query C($country: Country!, $language: Language!, $first: Int!, $filter: TitleFilter, $p: Platform!) {
  popularTitles(country: $country, first: $first, filter: $filter) { edges { node {
    content(country: $country, language: $language) { title externalIds { tmdbId } }
    offers(country: $country, platform: $p) { monetizationType standardWebURL deeplinkURL(platform: $p) package { clearName } }
  } } } }"""
for film in ["Godsend - Il male è rinato", "Papà scatenato", "Il ponte di San Luis Rey", "Coyote"]:
    for p in ["FIRE_TV", "ANDROID_TV", "ANDROID"]:
        st, d = post(Q, {"country": "IT", "language": "it", "first": 1, "filter": {"searchQuery": film}, "p": p})
        if d.get("errors"):
            print(film, p, "errore:", json.dumps(d["errors"])[:200]); continue
        for e in d["data"]["popularTitles"]["edges"][:1]:
            for o in e["node"]["offers"]:
                if o["monetizationType"] in ("FREE", "ADS"):
                    print(f"{film[:18]:18} {p:10} {o['package']['clearName']:12} {(o.get('deeplinkURL') or '-')[:230]}")
