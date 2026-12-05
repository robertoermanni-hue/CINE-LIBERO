"""Lettura dei file YAML in config/."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class GenreRule:
    tmdb_movie_genres: list[int] = field(default_factory=list)
    tmdb_tv_genres: list[int] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)


@dataclass
class PlatformInfo:
    name: str
    tmdb_provider_ids: list[int]
    start_s: int
    ads: str
    login: bool
    android_package: str
    metodo: str = "auto"  # auto | pagina | app: come aprire il film su questa piattaforma
    nuovo_task: bool = False  # True: aprila "per conto suo" (es. Rakuten: altrimenti banda nera)


@dataclass
class Collection:
    name: str
    tmdb_companies: list[int] = field(default_factory=list)
    persone: list[str] = field(default_factory=list)
    generi_tmdb: list[int] = field(default_factory=list)
    paese_origine: str | None = None
    anno_max: int | None = None
    includi_sempre: list[str] = field(default_factory=list)  # parole nel titolo
    da_tenere_docchio: list[str] = field(default_factory=list)  # titoli TMDB da cercare ogni notte
    youtube_canali: list[str] = field(default_factory=list)  # handle di canali ufficiali
    youtube_escludi: list[str] = field(default_factory=list)  # parole: playlist da scartare
    keywords: list[str] = field(default_factory=list)  # parole chiave TMDB (es. "sherlock holmes")
    solo_serie: bool = False
    archive: dict | None = None  # raccolta Internet Archive: {query, max_items}
    youtube_film: dict | list | None = None  # un canale (dict) o più canali (lista)  # film interi da un canale: {canale, min_minuti, lingua, max_video}


@dataclass
class Config:
    registi: list[str]
    generi: dict[str, GenreRule]
    piattaforme: dict[str, PlatformInfo]
    escluse_tmdb: list[int] = field(default_factory=list)  # servizi a pagamento da ignorare
    solo_piattaforme_note: bool = False  # True: solo piattaforme in piattaforme.yaml (con app per TV)
    attori: list[str] = field(default_factory=list)
    prioritari: list[str] = field(default_factory=list)  # attori/registi "primi fra tutti"
    collezioni: dict[str, Collection] = field(default_factory=dict)


def _read(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_config(path: Path) -> Config:
    path = Path(path)
    adata = _read(path / "attori.yaml") if (path / "attori.yaml").exists() else {}
    cdata = _read(path / "collezioni.yaml") if (path / "collezioni.yaml").exists() else {}
    collezioni = {name: Collection(name=name, **(c or {})) for name, c in (cdata.get("collezioni") or {}).items()}
    registi = _read(path / "registi.yaml").get("registi") or []
    generi = {name: GenreRule(**(rule or {}))
              for name, rule in (_read(path / "generi.yaml").get("generi") or {}).items()}
    pdata = _read(path / "piattaforme.yaml")
    piattaforme = {key: PlatformInfo(**info) for key, info in (pdata.get("piattaforme") or {}).items()}
    return Config(registi=[str(r) for r in registi], generi=generi, piattaforme=piattaforme,
                  escluse_tmdb=[int(i) for i in pdata.get("escluse_tmdb") or []],
                  solo_piattaforme_note=bool(pdata.get("solo_piattaforme_note", False)),
                  attori=[str(a) for a in adata.get("attori") or []],
                  prioritari=[str(a) for a in adata.get("prioritari") or []],
                  collezioni=collezioni)
