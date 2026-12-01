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


@dataclass
class Config:
    registi: list[str]
    generi: dict[str, GenreRule]
    piattaforme: dict[str, PlatformInfo]
    escluse_tmdb: list[int] = field(default_factory=list)  # servizi a pagamento da ignorare
    attori: list[str] = field(default_factory=list)
    prioritari: list[str] = field(default_factory=list)  # attori/registi "primi fra tutti"


def _read(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_config(path: Path) -> Config:
    path = Path(path)
    adata = _read(path / "attori.yaml") if (path / "attori.yaml").exists() else {}
    registi = _read(path / "registi.yaml").get("registi") or []
    generi = {name: GenreRule(**(rule or {}))
              for name, rule in (_read(path / "generi.yaml").get("generi") or {}).items()}
    pdata = _read(path / "piattaforme.yaml")
    piattaforme = {key: PlatformInfo(**info) for key, info in (pdata.get("piattaforme") or {}).items()}
    return Config(registi=[str(r) for r in registi], generi=generi, piattaforme=piattaforme,
                  escluse_tmdb=[int(i) for i in pdata.get("escluse_tmdb") or []],
                  attori=[str(a) for a in adata.get("attori") or []],
                  prioritari=[str(a) for a in adata.get("prioritari") or []])
