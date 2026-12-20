"""Sağlık kontrolü ve istek loglama testleri (TASK-20)."""

import logging
import sqlite3

import pytest

from app import database, health
from app import main as main_module


def test_health_saglikliyken_200_ve_ozet_bilgi(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["durum"] == "ok"
    assert body["veritabani"] == "ok"
    assert body["surum"] == main_module.app.version
    assert body["ortam"] == main_module.settings.app_env
    assert body["commit"] == main_module.settings.git_commit
    assert body["calisma_suresi_sn"] >= 0
    assert body["zaman"].endswith("+00:00")


def test_health_veritabani_erisilemezse_503(client, monkeypatch):
    def bozuk_baglanti():
        raise sqlite3.OperationalError("unable to open database file")

    monkeypatch.setattr(database, "get_connection", bozuk_baglanti)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["durum"] == "hata"
    assert response.json()["veritabani"] == "erisilemiyor"


def test_health_head_istegi_desteklenir(client):
    response = client.head("/health")
    assert response.status_code == 200
    assert response.content == b""


def test_health_head_veritabani_yoksa_503(client, monkeypatch):
    monkeypatch.setattr(health, "check_database", lambda: False)
    assert client.head("/health").status_code == 503


def test_health_dokumantasyonda_tek_kez_gorunur(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert set(paths["/health"]) == {"get"}


def test_kok_endpoint_saglik_adresini_gosterir(client):
    assert client.get("/").json()["saglik"] == "/health"


def test_her_cevapta_request_id_basligi_olur(client):
    response = client.get("/shipments/KG100000175TR")
    assert len(response.headers["X-Request-ID"]) == 12


def test_istemcinin_request_id_degeri_korunur(client):
    response = client.get("/", headers={"X-Request-ID": "demo-123"})
    assert response.headers["X-Request-ID"] == "demo-123"


def test_istek_loglanir(client, caplog):
    with caplog.at_level(logging.INFO, logger="kargo.istek"):
        client.get("/shipments/KG100000175TR", headers={"X-Request-ID": "log-test"})
    satir = next(r for r in caplog.records if "log-test" in r.getMessage())
    assert satir.levelno == logging.INFO
    assert "yol=/shipments/KG100000175TR durum=200" in satir.getMessage()


def test_hatali_istek_warning_seviyesinde_loglanir(client, caplog):
    with caplog.at_level(logging.INFO, logger="kargo.istek"):
        client.get("/shipments/KG100000176TR", headers={"X-Request-ID": "hata-test"})
    satir = next(r for r in caplog.records if "hata-test" in r.getMessage())
    assert satir.levelno == logging.WARNING
    assert "durum=422" in satir.getMessage()


def test_health_yoklamasi_info_seviyesinde_loglanmaz(client, caplog):
    with caplog.at_level(logging.INFO, logger="kargo.istek"):
        client.get("/health", headers={"X-Request-ID": "sessiz"})
    assert not [r for r in caplog.records if "sessiz" in r.getMessage()]


def test_beklenmeyen_hata_error_seviyesinde_loglanir(client, caplog, monkeypatch):
    from app import repository

    def patlayan(*args, **kwargs):
        raise RuntimeError("beklenmeyen")

    monkeypatch.setattr(repository, "get_shipment_detail", patlayan)
    with caplog.at_level(logging.INFO, logger="kargo.istek"):
        with pytest.raises(RuntimeError):
            client.get("/shipments/KG100000175TR", headers={"X-Request-ID": "patla"})
    satir = next(r for r in caplog.records if "patla" in r.getMessage())
    assert satir.levelno == logging.ERROR


def test_kok_adres_head_istegini_kabul_eder(client):
    """TASK-23: Render loglarında görülen 'HEAD / 405 Method Not Allowed' hatası."""
    response = client.head("/")
    assert response.status_code == 200
    assert response.content == b""


def test_kok_adres_dokumantasyonda_yalnizca_get(client):
    assert set(client.get("/openapi.json").json()["paths"]["/"]) == {"get"}
