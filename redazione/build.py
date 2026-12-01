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
from datetime import datetime, timezone
from pathlib import Path

from .archive import archive_titles
from .config import Config, load_config
from .http import make_session
from .linkcheck import drop_dead_direct_links
from .merge import merge
from .models import Catalog, Title
from .tmdb import Tmdb

MIN_RATIO = 0.5  # sotto metà dei titoli di ieri non si pubblica
log = logging.getLogger("redazione")


def collect_tmdb(tmdb, cfg: Config) -> list[Title]:
    wanted: list[tuple[str, int]] = []

    def add(kind, ids):
        wanted.extend((kind, i) for i in ids if (kind, i) not in wanted)

    for label, rule in cfg.generi.items():
        for kind in ("movie", "tv"):
            try:
                add(kind, tmdb.discover(kind, rule))
            except Exception as e:
                log.warning("Ricerca TMDB %s/%s fallita: %s", label, kind, e)
    for name in cfg.registi:
        try:
            add("movie", tmdb.director_titles(name))
        except Exception as e:
            log.warning("Regista %s: ricerca fallita: %s", name, e)
    titles = []
    for kind, tmdb_id in wanted:
        try:
            t = tmdb.title(kind, tmdb_id, cfg)
        except Exception as e:
            log.warning("TMDB %s/%s saltato: %s", kind, tmdb_id, e)
            continue
        if t:
            titles.append(t)
    return titles


def _previous_count(path: Path | None) -> int:
    if not path or not Path(path).exists():
        return 0
    try:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            return len(json.load(f).get("titles", []))
    except Exception as e:
        log.warning("Catalogo precedente illeggibile (%s): lo ignoro", e)
        return 0


def run(config_dir: Path, out: Path, previous: Path | None, *, tmdb, archive_fn, check_fn) -> int:
    started = time.monotonic()
    cfg = load_config(config_dir)
    titles = collect_tmdb(tmdb, cfg)
    try:
        titles += archive_fn(cfg)
    except Exception as e:
        log.warning("Internet Archive non disponibile: %s", e)
    titles = check_fn(merge(titles, cfg.registi))

    prev = _previous_count(previous)
    if not titles or (prev and len(titles) < prev * MIN_RATIO):
        log.error("Catalogo troppo piccolo (%d titoli, ieri %d): NON pubblicato", len(titles), prev)
        return 2

    platforms = {k: {"name": p.name, "android_package": p.android_package} for k, p in cfg.piattaforme.items()}
    for key, name in getattr(tmdb, "seen_providers", {}).items():
        platforms.setdefault(key, {"name": name, "android_package": ""})
    catalog = Catalog(titles=titles, platforms=platforms,
                      generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(catalog.to_dict(), f, ensure_ascii=False, separators=(",", ":"))
    tmp.replace(out)

    per_platform = Counter(s.platform for t in titles for s in t.sources)
    print(f"Titoli: {len(titles)} (ieri {prev}) · preferiti: {sum(t.favorite for t in titles)}")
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
               archive_fn=lambda cfg: archive_titles(session, cfg, args.archive_max),
               check_fn=lambda titles: drop_dead_direct_links(titles, session))


if __name__ == "__main__":
    sys.exit(main())
