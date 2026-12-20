"""Comando principale: python -m redazione.build --config config --out dist/catalogo.json.gz"""
from __future__ import annotations

import argparse
import gzip
import json
import logging
import os
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from .archive import archive_all
from .config import Config, load_config
from .http import make_session
from .justwatch import enrich_links
from .plex import enrich_plex
from .linkcheck import drop_dead_direct_links
from .lingue import fill_languages
from .merge import merge
from .models import Catalog, Title
from .tmdb import Tmdb
from .youtube import collection_youtube_titles

MIN_RATIO = 0.5  # sotto metà dei titoli di ieri non si pubblica
DETAIL_WORKERS = 8  # richieste TMDB in parallelo (ben sotto il limite di TMDB)
log = logging.getLogger("redazione")


def collect_tmdb(tmdb, cfg: Config, workers: int = DETAIL_WORKERS) -> list[Title]:
    wanted: dict[tuple[str, int], None] = {}  # dizionario come insieme ordinato

    def add(kind, ids):
        for i in ids:
            wanted.setdefault((kind, i), None)

    for label, rule in cfg.generi.items():
        for kind in ("movie", "tv"):
            try:
                add(kind, tmdb.discover(kind, rule))
            except Exception as e:
                log.warning("Ricerca TMDB %s/%s fallita: %s", label, kind, e)
    for c in cfg.collezioni.values():
        for kind in ("movie", "tv"):
            try:
                add(kind, tmdb.discover_collection(kind, c))
            except Exception as e:
                log.warning("Collezione %s/%s: ricerca fallita: %s", c.name, kind, e)
        for name in c.da_tenere_docchio:
            try:
                tv_id = tmdb.search_tv(name)
            except Exception as e:
                log.warning("Titolo da tenere d'occhio %s: %s", name, e)
                continue
            if tv_id:
                add("tv", [tv_id])
            else:
                log.warning("Titolo da tenere d'occhio non trovato su TMDB: %s", name)
    people = [(n, tmdb.director_titles) for n in cfg.registi]
    people += [(n, tmdb.director_titles) for c in cfg.collezioni.values() for n in c.persone]
    people += [(n, tmdb.actor_titles) for n in dict.fromkeys([*cfg.prioritari, *cfg.attori])]
    for name, fetch in people:
        try:
            add("movie", fetch(name))
        except Exception as e:
            log.warning("%s: ricerca fallita: %s", name, e)

    def detail(item):
        kind, tmdb_id = item
        try:
            return tmdb.title(kind, tmdb_id, cfg)
        except Exception as e:
            log.warning("TMDB %s/%s saltato: %s", kind, tmdb_id, e)
            return None

    log.info("Schede TMDB da controllare: %d", len(wanted))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return [t for t in pool.map(detail, wanted) if t]


def _previous_count(path: Path | None) -> int:
    if not path or not Path(path).exists():
        return 0
    try:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            return len(json.load(f).get("titles", []))
    except Exception as e:
        log.warning("Catalogo precedente illeggibile (%s): lo ignoro", e)
        return 0


def run(config_dir: Path, out: Path, previous: Path | None, *, tmdb, archive_fn, check_fn,
        youtube_fn=lambda cfg: [], links_fn=lambda titles, names: titles) -> int:
    started = time.monotonic()
    cfg = load_config(config_dir)
    titles = collect_tmdb(tmdb, cfg)
    try:
        titles += archive_fn(cfg)
    except Exception as e:
        log.warning("Internet Archive non disponibile: %s", e)
    try:
        titles += youtube_fn(cfg)
    except Exception as e:
        log.warning("YouTube non disponibile: %s", e)
    titles = check_fn(merge(titles, cfg.registi, cfg.attori, cfg.prioritari))

    platforms = {k: {"name": p.name, "android_package": p.android_package, "new_task": p.nuovo_task,
                     "method": p.metodo}
                 for k, p in cfg.piattaforme.items()}
    for key, name in getattr(tmdb, "seen_providers", {}).items():
        platforms.setdefault(key, {"name": name, "android_package": ""})
    try:
        titles = links_fn(titles, {k: v["name"] for k, v in platforms.items()})
    except Exception as e:
        log.warning("Collegamenti diretti non disponibili: %s", e)
    titles = fill_languages(titles)

    prev = _previous_count(previous)
    if not titles or (prev and len(titles) < prev * MIN_RATIO):
        log.error("Catalogo troppo piccolo (%d titoli, ieri %d): NON pubblicato", len(titles), prev)
        return 2

    catalog = Catalog(titles=titles, platforms=platforms, collections=list(cfg.collezioni), genres=list(cfg.generi),
                      people={"registi": cfg.registi, "attori": cfg.attori, "prioritari": cfg.prioritari},
                      generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(catalog.to_dict(), f, ensure_ascii=False, separators=(",", ":"))
    tmp.replace(out)

    per_platform = Counter(s.platform for t in titles for s in t.sources)
    print(f"Titoli: {len(titles)} (ieri {prev}) · preferiti: {sum(t.favorite for t in titles)}"
          f" · prioritari: {sum(t.priority == 2 for t in titles)}")
    for name in cfg.collezioni:
        print(f"  [sezione] {name}: {sum(name in t.collections for t in titles)}")
    for k, n in per_platform.most_common():
        print(f"  {platforms.get(k, {}).get('name', k)}: {n}")
    print(f"Durata: {time.monotonic() - started:.0f} s · file: {out} ({out.stat().st_size // 1024} KB)")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Costruisce il catalogo CineLibero")
    ap.add_argument("--config", type=Path, default=Path("config"))
    ap.add_argument("--out", type=Path, default=Path("dist/catalogo.json.gz"))
    ap.add_argument("--previous", type=Path)
    ap.add_argument("--archive-max", type=int, default=2000)
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    token = os.environ.get("TMDB_TOKEN")
    if not token:
        log.error("Manca la variabile TMDB_TOKEN")
        return 1
    session = make_session()
    return run(args.config, args.out, args.previous, tmdb=Tmdb(token, session),
               archive_fn=lambda cfg: archive_all(session, cfg, args.archive_max),
               check_fn=lambda titles: drop_dead_direct_links(titles, session),
               youtube_fn=lambda cfg: collection_youtube_titles(session, os.environ.get("YOUTUBE_API_KEY"), cfg,
                                                                     args.previous),
               links_fn=lambda titles, names: enrich_plex(enrich_links(titles, session, names), session))


if __name__ == "__main__":
    sys.exit(main())
