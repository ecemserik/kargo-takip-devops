"""Ortam değişkeni ile yapılandırma testleri (TASK-18)."""

import pytest
from fastapi.testclient import TestClient

from app import database
from app import main as main_module
from app.config import Settings, load_settings, parse_bool


def test_varsayilan_degerler():
    settings = load_settings({})
    assert settings == Settings(
        app_env="development", log_level="INFO", seed_data=True, git_commit="yerel"
    )


def test_degerler_ortamdan_okunur_ve_normalize_edilir():
    settings = load_settings(
        {"APP_ENV": " Production ", "LOG_LEVEL": "debug", "SEED_DATA": "false"}
    )
    assert settings == Settings(app_env="production", log_level="DEBUG", seed_data=False)


def test_gecersiz_app_env_hata_verir():
    with pytest.raises(ValueError, match="APP_ENV"):
        load_settings({"APP_ENV": "prod"})


def test_gecersiz_log_level_hata_verir():
    with pytest.raises(ValueError, match="LOG_LEVEL"):
        load_settings({"LOG_LEVEL": "VERBOSE"})


@pytest.mark.parametrize(
    ("value", "expected"),
    [("true", True), ("1", True), ("EVET", True), ("false", False), ("0", False), ("off", False)],
)
def test_parse_bool(value, expected):
    assert parse_bool("X", value) is expected


def test_gecersiz_bool_hata_verir():
    with pytest.raises(ValueError, match="SEED_DATA"):
        load_settings({"SEED_DATA": "belki"})


def test_kok_endpoint_ortami_ve_surumu_gosterir(client):
    body = client.get("/").json()
    assert body["ortam"] == main_module.settings.app_env
    assert body["surum"] == main_module.app.version


def test_seed_kapaliyken_veritabani_bos_baslar(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "bos.db"))
    monkeypatch.setattr(
        main_module,
        "settings",
        Settings(app_env="test", log_level="INFO", seed_data=False),
    )
    with TestClient(main_module.app) as client:
        assert client.get("/shipments").json() == []
        assert client.get("/").json()["ortam"] == "test"


def test_render_commit_kisaltilarak_okunur():
    settings = load_settings({"RENDER_GIT_COMMIT": "cbe209c1234567890abcdef"})
    assert settings.git_commit == "cbe209c"


def test_git_commit_yedek_degiskenden_okunur():
    assert load_settings({"GIT_COMMIT": "abcdef0123"}).git_commit == "abcdef0"
