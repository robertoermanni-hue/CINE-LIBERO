from redazione.config import load_config


def test_load_config_reads_three_files(tmp_path):
    (tmp_path / "registi.yaml").write_text("registi:\n  - Elio Petri\n", encoding="utf-8")
    (tmp_path / "generi.yaml").write_text(
        "generi:\n  Poliziesco:\n    tmdb_movie_genres: [80]\n    tmdb_tv_genres: [80]\n    keywords: []\n",
        encoding="utf-8")
    (tmp_path / "piattaforme.yaml").write_text(
        "piattaforme:\n  raiplay:\n    name: RaiPlay\n    tmdb_provider_ids: [222]\n    start_s: 10\n"
        "    ads: breaks\n    login: true\n    android_package: it.rainet.androidtv\n", encoding="utf-8")
    cfg = load_config(tmp_path)
    assert cfg.registi == ["Elio Petri"]
    assert cfg.generi["Poliziesco"].tmdb_movie_genres == [80]
    assert cfg.piattaforme["raiplay"].start_s == 10
    assert cfg.piattaforme["raiplay"].login is True


def test_empty_registi_list_is_allowed(tmp_path):
    (tmp_path / "registi.yaml").write_text("registi: []\n", encoding="utf-8")
    (tmp_path / "generi.yaml").write_text("generi: {}\n", encoding="utf-8")
    (tmp_path / "piattaforme.yaml").write_text("piattaforme: {}\n", encoding="utf-8")
    assert load_config(tmp_path).registi == []


def test_load_attori_and_priority(tmp_path):
    (tmp_path / "registi.yaml").write_text("registi: [Jim Jarmusch]\n", encoding="utf-8")
    (tmp_path / "attori.yaml").write_text("prioritari: [Gian Maria Volonté]\nattori: [Meryl Streep]\n",
                                          encoding="utf-8")
    (tmp_path / "generi.yaml").write_text("generi: {}\n", encoding="utf-8")
    (tmp_path / "piattaforme.yaml").write_text("piattaforme: {}\n", encoding="utf-8")
    cfg = load_config(tmp_path)
    assert cfg.prioritari == ["Gian Maria Volonté"]
    assert cfg.attori == ["Meryl Streep"]


def test_attori_file_optional(tmp_path):
    for f, body in [("registi.yaml", "registi: []\n"), ("generi.yaml", "generi: {}\n"),
                    ("piattaforme.yaml", "piattaforme: {}\n")]:
        (tmp_path / f).write_text(body, encoding="utf-8")
    cfg = load_config(tmp_path)
    assert cfg.attori == [] and cfg.prioritari == []


def _base(tmp_path):
    for f, body in [("registi.yaml", "registi: []\n"), ("generi.yaml", "generi: {}\n"),
                    ("piattaforme.yaml", "piattaforme: {}\n")]:
        (tmp_path / f).write_text(body, encoding="utf-8")


def test_load_collezioni(tmp_path):
    _base(tmp_path)
    (tmp_path / "collezioni.yaml").write_text(
        "collezioni:\n  Studio Ghibli:\n    tmdb_companies: [10342]\n    persone: [Hayao Miyazaki]\n"
        "  Anime classici:\n    generi_tmdb: [16]\n    paese_origine: JP\n    anno_max: 1995\n"
        "    includi_sempre: [Gundam]\n    youtube_canali: ['@GundamInfo']\n", encoding="utf-8")
    c = load_config(tmp_path).collezioni
    assert list(c) == ["Studio Ghibli", "Anime classici"]
    assert c["Studio Ghibli"].tmdb_companies == [10342] and c["Studio Ghibli"].anno_max is None
    assert c["Anime classici"].paese_origine == "JP" and c["Anime classici"].youtube_canali == ["@GundamInfo"]


def test_collezioni_file_optional(tmp_path):
    _base(tmp_path)
    assert load_config(tmp_path).collezioni == {}
