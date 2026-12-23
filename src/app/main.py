"""Kargo Gönderi Takip Sistemi - FastAPI uygulaması."""

import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response

from app import database
from app.config import load_settings
from app.database import init_db
from app.health import router as health_router
from app.routes import router as shipments_router
from app.seed import seed_if_empty

# Ayarlar açılışta bir kez okunur; geçersiz değer varsa uygulama burada durur.
settings = load_settings()

# Log zamanları her ortamda UTC ve ISO-8601 biçimindedir (sunucu saat diliminden bağımsız).
logging.Formatter.converter = time.gmtime
logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)
logger = logging.getLogger("kargo")
request_logger = logging.getLogger("kargo.istek")

# Sık yoklanan izleme uç noktaları INFO yerine DEBUG seviyesinde loglanır;
# böylece Render/Docker/UptimeRobot yoklamaları gerçek istekleri boğmaz.
QUIET_PATHS = {"/health"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.settings = settings
    # Uygulama açılırken: tabloları oluştur, izin verilmişse örnek verileri yükle
    init_db()
    if settings.seed_data:
        seed_if_empty()
    logger.info(
        "Uygulama başlatıldı: ortam=%s, commit=%s, log_seviyesi=%s, ornek_veri=%s, veritabani=%s",
        settings.app_env,
        settings.git_commit,
        settings.log_level,
        settings.seed_data,
        database.DB_PATH,
    )
    yield
    logger.info("Uygulama kapanıyor")


app = FastAPI(
    title="Kargo Gönderi Takip Sistemi",
    description="Gönderi oluşturma, takip numarasıyla sorgulama ve durum takibi API'si.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Her isteği tek satırda loglar ve X-Request-ID başlığı ekler.

    İstemci X-Request-ID gönderirse o kullanılır; böylece bir isteğin izi
    loglarda baştan sona takip edilebilir.
    """
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        request_logger.exception(
            "id=%s yontem=%s yol=%s beklenmeyen hata",
            request_id,
            request.method,
            request.url.path,
        )
        raise

    duration_ms = (time.perf_counter() - started) * 1000
    if response.status_code >= 500:
        level = logging.ERROR
    elif response.status_code >= 400:
        level = logging.WARNING
    elif request.url.path in QUIET_PATHS:
        level = logging.DEBUG
    else:
        level = logging.INFO

    request_logger.log(
        level,
        "id=%s yontem=%s yol=%s durum=%d sure_ms=%.1f",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    response.headers["X-Request-ID"] = request_id
    return response


app.include_router(health_router)
app.include_router(shipments_router)


@app.head("/", include_in_schema=False)
def root_head() -> Response:
    """Gövdesiz yoklamalar için (Render ve izleme araçları HEAD / gönderir).

    Önceden yalnızca GET tanımlı olduğu için bu istekler 405 Method Not Allowed
    alıyor ve loglarda hata gibi görünüyordu (bkz. TASK-23).
    """
    return Response(status_code=200)


@app.get("/", tags=["Genel"])
def root():
    return {
        "uygulama": "Kargo Gönderi Takip Sistemi",
        "surum": app.version,
        "ortam": settings.app_env,
        "dokumantasyon": "/docs",
        "saglik": "/health",
    }
