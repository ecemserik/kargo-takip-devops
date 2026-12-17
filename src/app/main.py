"""Kargo Gönderi Takip Sistemi - FastAPI uygulaması."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import database
from app.config import load_settings
from app.database import init_db
from app.routes import router as shipments_router
from app.seed import seed_if_empty

# Ayarlar açılışta bir kez okunur; geçersiz değer varsa uygulama burada durur.
settings = load_settings()

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("kargo")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Uygulama açılırken: tabloları oluştur, izin verilmişse örnek verileri yükle
    init_db()
    if settings.seed_data:
        seed_if_empty()
    logger.info(
        "Uygulama başlatıldı: ortam=%s, log_seviyesi=%s, ornek_veri=%s, veritabani=%s",
        settings.app_env,
        settings.log_level,
        settings.seed_data,
        database.DB_PATH,
    )
    yield


app = FastAPI(
    title="Kargo Gönderi Takip Sistemi",
    description="Gönderi oluşturma, takip numarasıyla sorgulama ve durum takibi API'si.",
    version="0.6.0",
    lifespan=lifespan,
)

app.include_router(shipments_router)


@app.get("/", tags=["Genel"])
def root():
    return {
        "uygulama": "Kargo Gönderi Takip Sistemi",
        "surum": app.version,
        "ortam": settings.app_env,
        "dokumantasyon": "/docs",
    }
