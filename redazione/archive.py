"""Client Internet Archive: film liberi riproducibili dentro l'app (famiglia "direct")."""
from __future__ import annotations

import logging
import re
from urllib.parse import quote

from .config import Config
from .http import get_json
from .models import Source, Title
from .subject import shorten

SEARCH = "https://archive.org/advancedsearch.php"
METADATA = "https://archive.org/metadata"
DOWNLOAD = "https://archive.org/download"
QUERY = ("collection:(feature_films OR film_noir) AND mediatype:movies AND year:[1890 TO 1963] AND "
         "subject:(crime OR drama OR noir OR documentary OR spy OR mystery OR detective OR horror OR thriller "
         "OR western OR \"science fiction\")")
PAGE_ROWS = 500
MAX_BYTES = 4 * 1024 ** 3
# Film USA fino al 1963: senza rinnovo del copyright sono di pubblico dominio.
# Le licenze "libere" le dichiara chi carica, quindi non contano: anno certo o niente.
FREE_UNTIL_YEAR = 1963
# Film non in inglese: diritti ripristinati negli USA nel 1996, liberi solo fino al 1930.
FOREIGN_FREE_UNTIL_YEAR = 1930
# parola nel soggetto IA -> categoria dell'app (usata solo se presente in generi.yaml)
SUBJECT_MAP = {
    "noir": "Poliziesco", "crime": "Poliziesco", "detective": "Poliziesco", "gangster": "Poliziesco",
    "police": "Poliziesco", "drama": "Drammatico", "documentary": "Documentario",
    "spy": "Spy story", "espionage": "Spy story", "mystery": "Mistero",
    "film noir": "Noir", "horror": "Horror", "thriller": "Thriller", "western": "Western",
    "science fiction": "Fantascienza", "sci-fi": "Fantascienza", "war film": "Guerra", "world war": "Guerra",
}
LANG = {"eng": "en", "english": "en", "ita": "it", "italian": "it", "fre": "fr", "french": "fr",
        "ger": "de", "german": "de", "rus": "ru", "russian": "ru", "spa": "es", "spanish": "es"}

SUB_EXT = (".srt", ".vtt")
# parola nel nome del file di sottotitoli -> lingua ("Film_ita.srt", "film.en.vtt", "Film - English.srt")
SUB_LANG_RE = {
    "it": re.compile(r"(?:^|[^a-z])(it|ita|italian|italiano)(?:[^a-z]|$)"),
    "en": re.compile(r"(?:^|[^a-z])(en|eng|english|inglese)(?:[^a-z]|$)"),
    "fr": re.compile(r"(?:^|[^a-z])(fr|fre|fra|french|fran[cç]ais)(?:[^a-z]|$)"),
    "es": re.compile(r"(?:^|[^a-z])(es|spa|esp|spanish|espanol)(?:[^a-z]|$)"),
    "de": re.compile(r"(?:^|[^a-z])(de|ger|deu|german|deutsch)(?:[^a-z]|$)"),
    "pt": re.compile(r"(?:^|[^a-z])(pt|por|portuguese)(?:[^a-z]|$)"),
}

log = logging.getLogger(__name__)


def _as_list(v) -> list[str]:
    if v is None:
        return []
    items = v if isinstance(v, list) else [v]
    out = []
    for i in items:
        out += [p.strip() for p in str(i).split(";") if p.strip()]
    return out


def _first(v) -> str:
    items = _as_list(v) if not isinstance(v, str) else [v]
    return items[0] if items else ""


def _minutes(runtime) -> int | None:
    s = _first(runtime)
    if m := re.fullmatch(r"(\d+):(\d{1,2}):(\d{1,2})", s):
        return int(m[1]) * 60 + int(m[2])
    if m := re.fullmatch(r"(\d{1,3}):(\d{1,2})", s):
        return int(m[1])
    if m := re.match(r"(\d+)\s*min", s, re.I):
        return int(m[1])
    return None


def _genres(subjects: list[str], cfg: Config) -> list[str]:
    out: list[str] = []
    text = " ".join(subjects).lower()
    for word, label in SUBJECT_MAP.items():
        if word in text and label in cfg.generi and label not in out:
            out.append(label)
    return out


def _best_mp4(files: list[dict]) -> dict | None:
    mp4 = [f for f in files if f.get("name", "").lower().endswith(".mp4")
           and int(f.get("size") or 0) < MAX_BYTES]
    return max(mp4, key=lambda f: int(f.get("size") or 0), default=None)


def subtitle_files(ident: str, files: list[dict], default_lang: str) -> dict[str, str]:
    """File di sottotitoli dell'elemento: lingua -> indirizzo. Senza lingua nel nome vale quella del film
    (di solito l'inglese: sono trascrizioni). Si preferisce .srt a .vtt."""
    out: dict[str, str] = {}
    for f in sorted(files, key=lambda f: not f.get("name", "").lower().endswith(".srt")):
        name = f.get("name", "")
        low = name.lower()
        if not low.endswith(SUB_EXT):
            continue
        stem = low.rsplit(".", 1)[0]
        lang = next((k for k, rx in SUB_LANG_RE.items() if rx.search(stem)), default_lang or "en")
        out.setdefault(lang, f"{DOWNLOAD}/{ident}/{quote(name)}")
    return out


def archive_titles(session, cfg: Config, max_items: int = 2000) -> list[Title]:
    return _search(session, QUERY, max_items, lambda doc: _title(session, doc, cfg))


def archive_collection(session, coll_cfg: dict, collection: str) -> list[Title]:
    """Raccolta tematica (es. cartoni classici): nessun filtro di genere, stesse regole sul pubblico dominio."""
    query = f"({coll_cfg['query']}) AND mediatype:movies AND year:[1890 TO 1963]"
    return _search(session, query, coll_cfg.get("max_items", 500),
                   lambda doc: _title(session, doc, None, collection))


def _search(session, query: str, max_items: int, make) -> list[Title]:
    titles: list[Title] = []
    page, seen = 1, 0
    while seen < max_items:
        data = get_json(session, SEARCH, params={
            "q": query, "fl[]": ["identifier", "title", "year", "subject"],
            # ordine fisso, dai più scaricati: aggiungere generi non deve far uscire i film già presenti
            "sort[]": ["downloads desc", "identifier asc"],
            "rows": PAGE_ROWS, "page": page, "output": "json"})
        docs = data.get("response", {}).get("docs", [])
        if not docs:
            break
        for doc in docs[: max_items - seen]:
            seen += 1
            try:
                t = make(doc)
            except Exception as e:  # un elemento rotto non ferma il resto
                log.warning("Internet Archive %s saltato: %s", doc.get("identifier"), e)
                continue
            if t:
                titles.append(t)
        if len(docs) < PAGE_ROWS:
            break
        page += 1
    return titles


def _title(session, doc: dict, cfg: Config | None, collection: str | None = None) -> Title | None:
    ident = doc["identifier"]
    genres = _genres(_as_list(doc.get("subject")), cfg) if cfg else []
    if cfg and not genres:
        return None
    m = get_json(session, f"{METADATA}/{ident}")
    best = _best_mp4(m.get("files", []))
    if not best:
        return None
    md = m.get("metadata", {})
    year = str(doc.get("year") or md.get("year") or md.get("date") or "")[:4]
    if in_title := re.search(r"\((1[89]\d\d|20\d\d)\)", _first(doc.get("title"))):
        year = in_title[1]
    raw_lang = _first(md.get("language")).lower()
    lang = LANG.get(raw_lang, "")
    english = raw_lang == "" or lang == "en"
    limit = FREE_UNTIL_YEAR if english else FOREIGN_FREE_UNTIL_YEAR
    if not (year.isdigit() and int(year) <= limit):
        return None
    subs = subtitle_files(ident, m.get("files", []), lang)
    return Title(
        id=f"ia:{ident}", kind="movie", title=_first(doc.get("title")) or ident,
        year=int(year) if year.isdigit() else None,
        directors=_as_list(md.get("director")), countries=[], runtime_min=_minutes(md.get("runtime")),
        genres=genres, subject=shorten(re.sub(r"<[^>]+>", " ", _first(md.get("description")))),
        subject_source="archive", collections=[collection] if collection else [],
        sources=[Source(platform="archive", family="direct", url=f"{DOWNLOAD}/{ident}/{quote(best['name'])}",
                        start_s=2, ads="none", login=False, lang=lang, subs=sorted(subs), downloadable=True,
                        sub_files=subs)],
    )


def archive_all(session, cfg: Config, max_items: int = 2000) -> list[Title]:
    """Film per genere + raccolte tematiche delle sezioni (config/collezioni.yaml, chiave 'archive')."""
    out = archive_titles(session, cfg, max_items)
    for c in cfg.collezioni.values():
        if c.archive:
            try:
                out += archive_collection(session, c.archive, c.name)
            except Exception as e:
                log.warning("Internet Archive, raccolta %s non disponibile: %s", c.name, e)
    return out
