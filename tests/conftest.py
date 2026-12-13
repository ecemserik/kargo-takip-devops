"""Ortak test ayarları.

Her test kendi geçici veritabanını kullanır; böylece testler birbirini etkilemez
ve geliştirme sırasında kullanılan kargo.db dosyasına dokunulmaz.
"""

import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "test.db"))
    with TestClient(app) as test_client:  # açılışta tablolar + örnek veri yüklenir
        yield test_client
