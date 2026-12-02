"""Sonda: nomi tecnici delle piattaforme JustWatch in Italia e numero di titoli gratuiti per elenco paginato."""
import json
import requests

GQL = "https://apis.justwatch.com/graphql"
H = {"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"}

def q(query, variables):
    r = requests.post(GQL, headers=H, data=json.dumps({"query": query, "variables": variables}), timeout=30)
    print("HTTP", r.status_code)
    return r.json()

d = q("""query P($country: Country!, $platform: Platform!) {
  packages(country: $country, platform: $platform, includeAddons: false) { clearName shortName technicalName monetizationTypes }
}""", {"country": "IT", "platform": "WEB"})
pk = d.get("data", {}).get("packages", []) if "data" in d else []
print("errori:", d.get("errors"))
free = [p for p in pk if set(p.get("monetizationTypes") or []) & {"FREE", "ADS"}]
for p in free:
    print(f"  {p['clearName']:28} short={p['shortName']:6} tech={p['technicalName']} {p['monetizationTypes']}")

shorts = [p["shortName"] for p in free]
T = """query L($country: Country!, $language: Language!, $first: Int!, $after: String, $filter: TitleFilter) {
  popularTitles(country: $country, first: $first, after: $after, filter: $filter) {
    totalCount pageInfo { hasNextPage endCursor }
    edges { node { objectType content(country: $country, language: $language) { title externalIds { tmdbId } } } }
  }
}"""
for first in (100, 40):
    d = q(T, {"country": "IT", "language": "it", "first": first, "after": None,
              "filter": {"monetizationTypes": ["FREE", "ADS"], "packages": shorts}})
    if "errors" in d:
        print(first, "errori:", json.dumps(d["errors"])[:300]); continue
    pt = d["data"]["popularTitles"]
    print(f"first={first}: totalCount={pt['totalCount']} ricevuti={len(pt['edges'])} next={pt['pageInfo']['hasNextPage']}")
    print("  es:", [e['node']['content']['title'] for e in pt['edges'][:3]])
    break
