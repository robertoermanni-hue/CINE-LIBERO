"""Strutture dati del catalogo: il contratto con l'app Android."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

ATTRIBUTION = "Dati: TMDB. Disponibilità: JustWatch."
CATALOG_VERSION = 1


@dataclass
class Source:
    platform: str
    family: str  # "direct" (Guarda subito) | "platform"
    url: str
    start_s: int
    ads: str  # "none" | "short" | "breaks"
    login: bool
    lang: str
    subs: list[str]
    downloadable: bool
    query: str | None = None
    deeplink_tv: str | None = None  # intent:// per l'app Android TV (da JustWatch)
    deeplink_phone: str | None = None  # intent:// per l'app sul telefono
    audio: list[str] = field(default_factory=list)  # lingue dell'audio (codici ISO 639-1), se note
    sub_files: dict[str, str] = field(default_factory=dict)  # lingua -> file .srt/.vtt (lettore interno)
    yt_caps: list[str] | None = None  # YouTube: tracce caricate dal canale (None = non ancora controllato)


@dataclass
class Title:
    id: str
    kind: str  # "movie" | "tv"
    title: str
    year: int | None
    directors: list[str]
    countries: list[str]
    runtime_min: int | None
    genres: list[str]
    subject: str
    subject_source: str  # "tmdb-it" | "tmdb-en" | "archive"
    favorite: bool = False
    original_title: str | None = None
    cast: list[str] = field(default_factory=list)  # primi attori in ordine di cartellone
    priority: int = 0  # 2 = persona prioritaria, 1 = preferita, 0 = nessuna
    collections: list[str] = field(default_factory=list)
    episodes: dict | None = None  # serie: {"from": 1, "to": N, "total": T | None}
    orig_lang: str | None = None  # lingua originale (TMDB), es. "ja"
    sources: list[Source] = field(default_factory=list)


@dataclass
class Catalog:
    titles: list[Title]
    generated_at: str
    platforms: dict[str, dict] = field(default_factory=dict)  # chiave -> {name, android_package}
    collections: list[str] = field(default_factory=list)  # sezioni tematiche, in ordine
    genres: list[str] = field(default_factory=list)  # categorie, nell'ordine scelto dall'utente
    people: dict[str, list[str]] = field(default_factory=dict)  # liste dell'utente

    def to_dict(self) -> dict:
        return {
            "version": CATALOG_VERSION,
            "generated_at": self.generated_at,
            "attribution": ATTRIBUTION,
            "platforms": self.platforms,
            "collections": self.collections,
            "genres": self.genres,
            "people": self.people,
            "titles": [asdict(t) for t in self.titles],
        }
