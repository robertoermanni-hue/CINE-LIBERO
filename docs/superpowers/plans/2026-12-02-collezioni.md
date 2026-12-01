# Collezioni (Studio Ghibli, Anime classici) — piano di lavoro

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans. Steps use checkbox (`- [ ]`).

**Goal:** sezioni tematiche nel catalogo, definite in `config/collezioni.yaml`, alimentate da TMDB (studi, persone, generi, titoli da tenere d'occhio) e da playlist di canali YouTube ufficiali, con la regola "serie solo se dal primo episodio senza buchi".

**Spec:** `docs/specs/2026-12-01-cinelibero-design.md` (§5 + aggiunta approvata il 2 dicembre 2026: sezioni Ghibli e Anime classici, episodi "1-N di T").

## Global Constraints
- Costo zero: YouTube Data API con chiave gratuita (`YOUTUBE_API_KEY` nei Secrets), quota 10.000 unità/giorno; il lavoro deve restare sotto 2.000 unità.
- Solo canali YouTube ufficiali elencati a mano nel config; mai ricerca libera su YouTube.
- Senza `YOUTUBE_API_KEY` la build continua senza YouTube (avviso nel log).
- Serie: entra solo se gli episodi disponibili partono da 1 e sono consecutivi; mostra `episodes = {"from": 1, "to": N, "total": T|null}`.

## Review Focus
1. Playlist con episodi mancanti in mezzo (1,2,4) → si tengono solo 1-2. (Task 3)
2. Playlist con video privati/cancellati o bloccati in Italia → quei video non contano. (Task 3)
3. Chiave YouTube assente o quota finita → build prosegue, Gundam assente, catalogo pubblicato. (Task 4)
4. Titolo TMDB già nel catalogo che appartiene anche a una collezione → una scheda sola con la collezione aggiunta. (Task 2)
5. Persona della collezione non trovata su TMDB → avviso, si prosegue. (Task 2)

## Formato (aggiunte al catalogo)
`Title.collections: list[str]` · `Title.episodes: {"from":1,"to":N,"total":T|null} | null`
`catalog["collections"]: [nome, ...]` nell'ordine del config.

### Task 1: Modelli e configurazione collezioni
- `Collection(name, tmdb_companies: list[int], persone: list[str], generi_tmdb: list[int], paese_origine: str|None, anno_max: int|None, includi_sempre: list[str], da_tenere_docchio: list[str], youtube_canali: list[str])`
- `Config.collezioni: dict[str, Collection]` da `collezioni.yaml` (file opzionale).
- Test: lettura file; file assente → `{}`; `Catalog.to_dict()` contiene `collections`.

### Task 2: TMDB per le collezioni
- `Tmdb.discover_collection(kind, c) -> list[int]`: `with_companies` (studi) e/o `with_genres`+`with_origin_country`, sempre free|ads in IT.
- `Tmdb.search_tv(name) -> int | None` per i titoli da tenere d'occhio.
- `Tmdb.title()` legge anche `production_companies`, `genres` id, `origin_country`, `number_of_episodes` (tv → `episodes={"from":1,"to":T,"total":T}`) e salva gli id grezzi necessari all'assegnazione.
- `assign_collections(titles, cfg)`: una scheda è nella collezione se: studio in `tmdb_companies`; oppure persona (regista/cast) in `persone`; oppure (genere in `generi_tmdb` e paese = `paese_origine` e anno ≤ `anno_max`); oppure titolo contiene una parola di `includi_sempre`.
- Test: studio → collezione; anime giapponese 1978 → "Anime classici"; anime 2010 senza "Gundam" → no; "Gundam SEED" 2002 → sì; doppione con collezione aggiunta.

### Task 3: YouTube (canali ufficiali)
- `youtube_titles(session, key, channel_handle, collection) -> list[Title]`
  - `channels?forHandle=` → id; `playlists?channelId=` (paginato); per playlist `playlistItems` (paginato) e `videos?part=status,contentDetails` per scartare privati/non incorporabili/bloccati in IT.
  - Numero episodio dal titolo del video: regex su `第(\d+)話|Episode\s*(\d+)|Ep\.?\s*(\d+)|#\s*(\d+)`.
  - Tiene episodi consecutivi da 1; playlist senza episodio 1 → scartata; meno di 3 episodi → scartata.
  - Title: `id="yt:<playlistId>"`, `kind="tv"`, fonte `youtube` (`url=https://www.youtube.com/playlist?list=<id>`), `subject` dalla descrizione della playlist, `episodes={"from":1,"to":N,"total":None}`.
- Test: buco a metà; episodio 1 mancante; video bloccato in IT; video privato.

### Task 4: Build e workflow
- `run()` aggiunge collezioni TMDB + YouTube (se chiave), poi `assign_collections` dopo `merge`.
- Workflow: passa `YOUTUBE_API_KEY`.
- Test: senza chiave → exit 0 e catalogo con `collections`.
- Prova reale: esecuzione su GitHub, controllo sezioni.
