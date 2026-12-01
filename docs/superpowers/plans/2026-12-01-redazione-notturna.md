# Redazione notturna — piano di lavoro (piano 1 di 2)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** un programma Python che ogni notte, su GitHub Actions, costruisce `catalogo.json.gz` con i titoli gratuiti e legali dei generi scelti, e lo pubblica come release del repository privato.

**Architecture:** pacchetto `redazione/` con un modulo per fonte (TMDB, Internet Archive), un modulo di fusione e ordinamento, un controllo dei link e un comando `python -m redazione.build`. La configurazione (registi, generi, piattaforme) sta in file YAML modificabili a mano. Il catalogo è il contratto con l'app Android (piano 2).

**Tech Stack:** Python 3.12, requests, PyYAML, pytest, responses (mock HTTP), GitHub Actions, `gh` CLI.

**Spec:** `docs/specs/2026-12-01-cinelibero-design.md`

## Global Constraints

- Costo zero: nessun servizio a pagamento; limite di spesa GitHub a 0 €.
- Solo fonti ufficiali e legali; disponibilità TMDB in Italia solo per i tipi `free` e `ads` (mai `flatrate`, `rent`, `buy`).
- Fonti bloccate in Italia (Tubi, Kanopy, BBC iPlayer) escluse.
- Chiavi solo nei Secrets di GitHub (`TMDB_TOKEN`), mai nel codice né nel catalogo.
- Citazione obbligatoria nel catalogo: campo `attribution` = `"Dati: TMDB. Disponibilità: JustWatch."`.
- Soggetto: max 2 righe → max 160 caratteri, tagliato a fine parola con "…"; campo `subject_source` ∈ `tmdb-it`, `tmdb-en`, `archive`.
- Repository privato.

## Review Focus

1. Trama italiana assente → si usa l'inglese con `subject_source: "tmdb-en"`; mai soggetto vuoto se esiste un testo. (Task 3)
2. Stesso film da TMDB e da Internet Archive → una sola scheda con entrambe le fonti, non due schede. (Task 5)
3. Regista della lista non trovato su TMDB o lista vuota → la build continua e scrive un avviso. (Task 3)
4. TMDB irraggiungibile o errore 429 → 3 tentativi con attesa; se alla fine il catalogo ha meno del 50% dei titoli del giorno prima, NON si pubblica e resta quello di ieri. (Task 7)
5. Elemento Internet Archive senza file video riproducibile (mp4) → escluso. (Task 4)

## Struttura dei file

```
cinelibero/
  redazione/
    __init__.py
    models.py        # Title, Source, Catalog + to_dict
    config.py        # lettura YAML
    subject.py       # accorcia il soggetto
    http.py          # sessione requests con tentativi
    tmdb.py          # client TMDB → Title
    archive.py       # client Internet Archive → Title
    merge.py         # fusione, ordinamento fonti e titoli
    linkcheck.py     # verifica link diretti
    build.py         # comando principale
  config/
    registi.yaml     # registi preferiti (li fornisce l'utente)
    generi.yaml      # categorie → generi/parole chiave TMDB
    piattaforme.yaml # tempi, pubblicità, login per piattaforma
  tests/             # un file test_<modulo>.py per modulo
  requirements.txt
  .github/workflows/redazione.yml
```

## Formato del catalogo (contratto con l'app)

```json
{
  "version": 1,
  "generated_at": "2026-12-02T03:10:00Z",
  "attribution": "Dati: TMDB. Disponibilità: JustWatch.",
  "titles": [{
    "id": "tmdb:movie:26451",
    "kind": "movie",
    "title": "Indagine su un cittadino al di sopra di ogni sospetto",
    "year": 1970, "directors": ["Elio Petri"], "countries": ["IT"],
    "runtime_min": 115,
    "genres": ["Poliziesco", "Drammatico", "Inchiesta"],
    "subject": "Un alto funzionario di polizia uccide l'amante e…",
    "subject_source": "tmdb-it",
    "favorite": true,
    "sources": [{
      "platform": "raiplay", "family": "platform",
      "url": "https://www.themoviedb.org/movie/26451/watch?locale=IT",
      "query": "Indagine su un cittadino al di sopra di ogni sospetto",
      "start_s": 10, "ads": "breaks", "login": true,
      "lang": "it", "subs": [], "downloadable": false
    }]
  }]
}
```
`family` ∈ `direct` (Guarda subito) | `platform`. `ads` ∈ `none` | `short` | `breaks`.
Limite noto: TMDB non fornisce il link al singolo titolo sulla piattaforma; `url` punta alla pagina "dove vederlo" e `query` serve all'app per cercare il titolo nella piattaforma. Il collegamento diretto per piattaforma si risolve nel piano 2 dopo la verifica sulla chiavetta (Task 0, punto C).

---

### Task 0: Preparazione (passaggi MANUALI dell'utente)

Niente codice. Ogni punto ha un risultato controllabile.

**A. Chiave TMDB gratuita**
- [ ] 1. Vai su https://www.themoviedb.org/signup e crea l'account (gratuito). Conferma l'email.
- [ ] 2. Accedi, clicca l'icona del profilo in alto a destra → **Impostazioni** → **API** nel menu di sinistra.
- [ ] 3. Clicca **Crea** / **Request an API key**, scegli **Developer**, accetta i termini.
- [ ] 4. Compila: tipo uso **Personal**, nome app "CineLibero", URL `https://github.com` (va bene qualunque), descrizione "uso personale, catalogo film gratuiti". Invia.
- [ ] 5. Nella pagina API copia il **Token di accesso in lettura (API Read Access Token)**, quello lungo che inizia con `eyJ`. Tienilo da parte: NON incollarlo in chat.
- Risultato: hai il token.

**B. Repository privato su GitHub**
- [ ] 1. Su https://github.com/new: nome `cinelibero`, **Private**, nessun file iniziale. **Create repository**.
- [ ] 2. Nel repository: **Settings** → **Secrets and variables** → **Actions** → **New repository secret**. Nome `TMDB_TOKEN`, valore il token del punto A5. **Add secret**.
- [ ] 3. Limite di spesa: https://github.com/settings/billing → sezione **Budgets and alerts** (o "Spending limits") → per Actions imposta **0 $** e seleziona "blocca l'uso oltre il limite". Se trovi già 0, lascia così.
- [ ] 4. Scrivi in chat "repository creato: <tuo-utente>/cinelibero". Claude lo collega alla sessione e ci carica il progetto.
- Risultato: Claude riesce a fare `git push` sul repository.

**C. Verifica app sulla chiavetta Strong** (serve al piano 2, si può fare in parallelo)
- [ ] 1. Dal Play Store della chiavetta installa: RaiPlay, Mediaset Infinity, La7, Pluto TV, Rakuten TV, Plex, YouTube, Arte (se presente).
- [ ] 2. Apri ciascuna una volta, fai il login gratuito dove richiesto.
- [ ] 3. Per ognuna scegli un film gratuito, cronometra col telefono dal clic su "riproduci" alla prima immagine (pubblicità compresa) e annota: secondi, se c'è pubblicità, se ha chiesto login.
- [ ] 4. Manda la tabella in chat. Claude aggiorna `config/piattaforme.yaml`.

**D. Lista registi**
- [ ] 1. Manda in chat i registi preferiti, uno per riga, con eventuali priorità (es. "1" per i preferitissimi).

---

### Task 1: Modelli, configurazione e scheletro del progetto

**Files:** Create `redazione/__init__.py`, `redazione/models.py`, `redazione/config.py`, `config/*.yaml`, `requirements.txt`, `tests/test_models.py`, `tests/test_config.py`

**Interfaces — Produces:**
- `@dataclass Source(platform: str, family: str, url: str, start_s: int, ads: str, login: bool, lang: str, subs: list[str], downloadable: bool, query: str | None = None)`
- `@dataclass Title(id: str, kind: str, title: str, year: int | None, directors: list[str], countries: list[str], runtime_min: int | None, genres: list[str], subject: str, subject_source: str, favorite: bool = False, sources: list[Source] = [])` (default con `field(default_factory=list)`)
- `Catalog(titles: list[Title], generated_at: str).to_dict() -> dict` (aggiunge `version: 1` e `attribution`)
- `load_config(path: Path) -> Config` con `Config.registi: list[str]`, `Config.generi: dict[str, GenreRule]`, `Config.piattaforme: dict[str, PlatformInfo]`
- `GenreRule(tmdb_movie_genres: list[int], tmdb_tv_genres: list[int], keywords: list[str])`
- `PlatformInfo(name: str, tmdb_provider_ids: list[int], start_s: int, ads: str, login: bool, android_package: str)`

Valori iniziali in `generi.yaml` (generi TMDB): Drammatico 18; Poliziesco 80 (tv 80); Inchiesta keywords ["investigative journalism", "political corruption", "journalism"]; Spy story keywords ["spy", "espionage"]; Documentario 99 (tv 99); Mistero 9648. Serie: stessi generi lato tv.
`piattaforme.yaml`: valori stimati (start_s: raiplay 10, mediaset 12, la7 10, pluto 6, rakuten 10, plex 8, youtube 5, archive 2), da correggere dopo Task 0-C. `tmdb_provider_ids` risolti in Task 3, step 1.
`registi.yaml`: lista vuota con commento d'esempio finché l'utente non la manda.

- [ ] **Step 1: test** `test_catalog_to_dict_has_version_and_attribution` (verifica `version == 1`, `attribution` esatta come in Global Constraints, `titles[0]["sources"][0]["ads"] == "breaks"`) e `test_load_config_reads_three_files` (su una cartella temporanea con YAML minimi).
- [ ] **Step 2:** `pytest -q` → FAIL (moduli mancanti).
- [ ] **Step 3:** implementa modelli e `load_config`; `requirements.txt`: `requests==2.32.*`, `PyYAML==6.0.*`, `pytest==8.*`, `responses==0.25.*`.
- [ ] **Step 4:** `pytest -q` → PASS.
- [ ] **Step 5:** commit "redazione: modelli e configurazione".

### Task 2: Soggetto e client HTTP con tentativi

**Files:** Create `redazione/subject.py`, `redazione/http.py`, `tests/test_subject.py`, `tests/test_http.py`

**Interfaces — Produces:**
- `shorten(text: str, max_chars: int = 160) -> str`
- `make_session() -> requests.Session` con 3 tentativi su 429/500/502/503/504, attesa crescente (backoff 1 s), timeout 20 s tramite `get_json(session, url, params=None, headers=None) -> dict`.

- [ ] **Step 1: test:** `shorten("parola " * 50)` ha lunghezza ≤ 160, finisce con "…" e non spezza parole; testo corto resta identico; spazi e a capo multipli ridotti a uno. `get_json` con `responses`: prima risposta 429, seconda 200 → restituisce il JSON; tre 503 → solleva `requests.HTTPError`.
- [ ] **Step 2:** FAIL. **Step 3:** implementa (`urllib3.util.Retry` montato su `HTTPAdapter`). **Step 4:** PASS. **Step 5:** commit.

### Task 3: Client TMDB

**Files:** Create `redazione/tmdb.py`, `tests/test_tmdb.py`, `tests/fixtures/tmdb_*.json`

**Interfaces:**
- Consumes: `get_json`, `shorten`, `Title`, `Source`, `Config`.
- Produces: `class Tmdb(token: str, session)` con
  - `free_provider_ids() -> dict[int, str]` (da `/watch/providers/movie?watch_region=IT`, mappati sui nomi in `piattaforme.yaml`)
  - `discover(kind: str, rule: GenreRule) -> list[int]` (`/discover/{movie|tv}` con `watch_region=IT`, `with_watch_monetization_types=free|ads`, generi in OR con `|`, parole chiave risolte via `/search/keyword`; massimo 10 pagine per regola)
  - `director_titles(name: str) -> list[int]` (`/search/person` → `/person/{id}/movie_credits`, solo `job == "Director"`); nome non trovato → lista vuota + `logging.warning`
  - `title(kind: str, tmdb_id: int, cfg: Config) -> Title | None` (`/{kind}/{id}?language=it-IT&append_to_response=credits,watch/providers`; se nessuna fonte `free`/`ads` in IT → `None`; se `overview` italiano vuoto rifà la chiamata `language=en-US` e mette `subject_source="tmdb-en"`)
  - Header: `Authorization: Bearer <token>`.

- [ ] **Step 1: test con fixture registrate a mano:** `test_title_builds_sources_only_free_and_ads` (fixture con flatrate+ads → una sola fonte, `ads` dalla config); `test_title_falls_back_to_english_overview` (Review Focus 1); `test_title_none_when_only_rent`; `test_director_not_found_returns_empty_and_warns` (usa `caplog`, Review Focus 3); `test_discover_uses_free_ads_and_region_IT` (verifica i parametri della richiesta).
- [ ] **Step 2:** FAIL. **Step 3:** implementa. `directors` dai `credits.crew` con job Director; `countries` da `production_countries[].iso_3166_1`; `genres` = nomi delle categorie di `generi.yaml` che combaciano. **Step 4:** PASS. **Step 5:** commit.
- [ ] **Step 6 (prova reale, con token):** `TMDB_TOKEN=... python -c "from redazione.tmdb import *; ..."` stampa i provider gratuiti in IT; Claude aggiorna `tmdb_provider_ids` in `piattaforme.yaml` e fa commit.

### Task 4: Client Internet Archive

**Files:** Create `redazione/archive.py`, `tests/test_archive.py`, `tests/fixtures/ia_*.json`

**Interfaces — Produces:** `archive_titles(session, cfg: Config, max_items: int = 2000) -> list[Title]`
- Ricerca: `https://archive.org/advancedsearch.php` con `q=collection:(feature_films OR film_noir) AND mediatype:movies AND subject:(crime OR drama OR noir OR documentary OR spy OR mystery)`, campi `identifier,title,year,description,creator,subject,runtime,language`, `output=json`, paginato a 500.
- Per ogni elemento: `https://archive.org/metadata/{identifier}`; sceglie il file `.mp4` più grande sotto 4 GB; nessun mp4 → escluso (Review Focus 5).
- Fonte: `platform="archive"`, `family="direct"`, `url="https://archive.org/download/{id}/{file}"`, `downloadable=True`, `ads="none"`, `login=False`.
- `id` del titolo: `"ia:{identifier}"`; `subject_source="archive"`.

- [ ] **Step 1: test:** `test_item_without_mp4_is_skipped`, `test_picks_largest_mp4_under_4gb`, `test_maps_subjects_to_genres` (subject "film noir" → "Poliziesco").
- [ ] **Step 2–5:** FAIL → implementa → PASS → commit.

### Task 5: Fusione e ordinamento

**Files:** Create `redazione/merge.py`, `tests/test_merge.py`

**Interfaces — Produces:** `merge(titles: list[Title], registi: list[str]) -> list[Title]`
- Chiave di fusione: titolo normalizzato (minuscole, senza accenti, punteggiatura e articoli iniziali it/en) + anno (tolleranza ±1). Il titolo TMDB vince sui metadati; le fonti si uniscono senza doppioni (`platform`+`url`).
- `favorite = True` se uno dei registi è in `registi` (confronto normalizzato).
- Fonti ordinate per `start_s` crescente.
- Titoli ordinati: preferiti prima, poi per `start_s` minimo, poi anno decrescente.

- [ ] **Step 1: test:** `test_same_film_from_tmdb_and_archive_becomes_one` (Review Focus 2: "The Third Man" 1949 da TMDB e "Third Man, The" 1950 da IA → 1 titolo, 2 fonti, prima `archive`); `test_favorites_first`; `test_different_films_same_title_different_year_not_merged` (anni distanti 5).
- [ ] **Step 2–5:** FAIL → implementa → PASS → commit.

### Task 6: Controllo link

**Files:** Create `redazione/linkcheck.py`, `tests/test_linkcheck.py`

**Interfaces — Produces:** `drop_dead_direct_links(titles: list[Title], session, workers: int = 8) -> list[Title]`
- Solo fonti `family == "direct"`: richiesta `HEAD` (segue i redirect); stato ≥ 400 o errore di rete → fonte tolta. Titolo senza più fonti → tolto. Fonti `platform` non toccate.

- [ ] **Step 1: test:** `test_dead_direct_source_removed`, `test_title_without_sources_removed`, `test_platform_sources_untouched`.
- [ ] **Step 2–5:** FAIL → implementa (`concurrent.futures.ThreadPoolExecutor`) → PASS → commit.

### Task 7: Comando di build e protezione dal catalogo vuoto

**Files:** Create `redazione/build.py`, `tests/test_build.py`

**Interfaces — Produces:** `python -m redazione.build --config config --out dist/catalogo.json.gz [--previous dist/precedente.json.gz]`
- Sequenza: config → TMDB (discover per ogni genere, film e serie, + titoli dei registi) → Internet Archive → merge → linkcheck → scrittura gzip.
- Un titolo che fallisce non ferma la build (log + avanti).
- Se `--previous` esiste e i nuovi titoli sono < 50% dei precedenti → exit code 2, nessun file scritto (Review Focus 4).
- Stampa a fine: numero titoli, per piattaforma, durata.

- [ ] **Step 1: test:** `test_build_writes_gzip_catalog` (client TMDB e IA finti), `test_build_refuses_when_catalog_shrinks_by_half`, `test_one_failing_title_does_not_stop_build`.
- [ ] **Step 2–5:** FAIL → implementa → PASS → commit.
- [ ] **Step 6 (prova reale):** `TMDB_TOKEN=... python -m redazione.build --config config --out dist/catalogo.json.gz` → termina con exit 0, stampa almeno 200 titoli. Claude mostra all'utente 5 schede di esempio in formato testo per controllo.

### Task 8: Lavoro notturno su GitHub Actions

**Files:** Create `.github/workflows/redazione.yml`

- Trigger: `schedule: cron "17 2 * * *"` (03:17 ora italiana d'inverno) + `workflow_dispatch` per lanciarlo a mano.
- Passi: checkout → setup-python 3.12 → `pip install -r requirements.txt` → `pytest -q` → scarica l'asset `catalogo.json.gz` dell'ultima release `catalogo` come `dist/precedente.json.gz` (se c'è) → build → `gh release upload catalogo dist/catalogo.json.gz --clobber` (crea la release `catalogo` se manca).
- `timeout-minutes: 30`; permessi `contents: write`; `TMDB_TOKEN` dai secrets.

- [ ] **Step 1:** scrivi il workflow; controlla la sintassi con `python -c "import yaml; yaml.safe_load(open('.github/workflows/redazione.yml'))"`.
- [ ] **Step 2:** push su GitHub; l'utente (o Claude con `gh`) lancia: `gh workflow run redazione.yml`.
- [ ] **Step 3:** `gh run watch` → stato **success**; `gh release view catalogo` mostra `catalogo.json.gz`.
- [ ] **Step 4:** controlla i minuti usati: `gh api /users/<utente>/settings/billing/actions` (o pagina Billing) → durata del run × 30 < 2.000.
- [ ] **Step 5:** commit "redazione: lavoro notturno".

---

## Rinviato di proposito
- Soggetto: il progetto prevede anche traduzione dell'inglese o incipit Wikipedia. Qui si usa la trama inglese così com'è, segnata `tmdb-en`; la traduzione gratuita si valuta più avanti.
- Fonti Library of Congress, Wikimedia/WikiFlix, YouTube ufficiali, Arte, Luce, Documentando: fase 5 del progetto, piano separato.

## Dopo questo piano
Piano 2: app Android (Kotlin, Compose for TV, Media3, Room, sincronizzazione Gist), che legge questo catalogo. Si scrive quando il Task 0-C (verifica sulla chiavetta) è fatto.
