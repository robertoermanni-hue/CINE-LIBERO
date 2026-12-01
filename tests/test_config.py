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
