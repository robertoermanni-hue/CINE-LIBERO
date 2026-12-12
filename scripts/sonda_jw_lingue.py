"""Sonda: JustWatch dice lingua audio e sottotitoli di ogni offerta?"""
import json, requests
GQL = "https://apis.justwatch.com/graphql"
Q = """query L($country: Country!, $language: Language!, $first: Int!, $filter: TitleFilter) {
  popularTitles(country: $country, first: $first, filter: $filter) { edges { node {
    content(country: $country, language: $language) { title originalTitle originalReleaseYear externalIds { tmdbId } }
    offers(country: $country, platform: WEB) { monetizationType package { clearName } audioLanguages subtitleLanguages
      videoTechnology audioTechnology presentationType }
  } } } }"""
for pkg in ["rai", "rkt", "plx", "ptv", "mdt", "chi"]:
    r = requests.post(GQL, json={"query": Q, "variables": {"country": "IT", "language": "it", "first": 6,
        "filter": {"packages": [pkg], "monetizationTypes": ["FREE", "ADS"]}}}, timeout=30,
        headers={"Content-Type": "application/json", "User-Agent": "CineLibero-sonda/1.0"})
    print("\n==", pkg, r.status_code)
    d = r.json()
    if d.get("errors"): print(str(d["errors"])[:400]); continue
    for e in d["data"]["popularTitles"]["edges"]:
        n = e["node"]; c = n["content"]
        print(" ", c["title"], "|", c["originalTitle"], c["originalReleaseYear"])
        for o in n["offers"]:
            print("     ", o["package"]["clearName"], o["monetizationType"], "audio", o["audioLanguages"], "sub", o["subtitleLanguages"])
