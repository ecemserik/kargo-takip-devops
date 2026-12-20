"""Sağlık kontrolü (health check) uç noktası.

Docker HEALTHCHECK, CI duman testi, Render health check ve harici izleme
(UptimeRobot) bu uç noktayı kullanır. Uygulama ayakta olsa bile veritabanına
erişilemiyorsa 503 döner; böylece "süreç çalışıyor ama iş görmüyor" durumu da
yakalanır.
"""

import sqlite3
import time
from datetime import UTC, datetime

from fastapi import APIRouter, Request, Response, status

from app import database

router = APIRouter(tags=["İzleme"])

_STARTED_AT = time.monotonic()


def check_database() -> bool:
    """Veritabanına bağlanıp basit bir sorgu çalıştırır; başarılıysa True döner."""
    try:
        conn = database.get_connection()
        try:
            conn.execute("SELECT 1 FROM shipments LIMIT 1").fetchall()
        finally:
            conn.close()
    except sqlite3.Error:
        return False
    return True


def _health_body(request: Request, db_ok: bool) -> dict:
    settings = request.app.state.settings
    return {
        "durum": "ok" if db_ok else "hata",
        "veritabani": "ok" if db_ok else "erisilemiyor",
        "surum": request.app.version,
        "ortam": settings.app_env,
        "commit": settings.git_commit,
        "calisma_suresi_sn": round(time.monotonic() - _STARTED_AT, 1),
        "zaman": datetime.now(UTC).isoformat(timespec="seconds"),
    }


@router.get("/health", summary="Sağlık kontrolü")
def health(request: Request, response: Response):
    """Uygulama ve veritabanı sağlıklıysa 200, veritabanına erişilemiyorsa 503 döner."""
    db_ok = check_database()
    if not db_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return _health_body(request, db_ok)


@router.head("/health", include_in_schema=False)
def health_head() -> Response:
    """Gövdesiz yoklama yapan izleme araçları için (ör. UptimeRobot HEAD isteği)."""
    code = status.HTTP_200_OK if check_database() else status.HTTP_503_SERVICE_UNAVAILABLE
    return Response(status_code=code)
