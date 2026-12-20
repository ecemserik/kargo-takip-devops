# Kargo Gönderi Takip Sistemi - Docker image
# python:3.12-slim hem Intel (amd64) hem Apple Silicon (arm64) için yayınlanır.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Güvenlik: uygulama root olmayan bir kullanıcıyla çalışır
RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /app/data \
    && chown appuser:appuser /app/data

# Önce sadece bağımlılıklar: kod değişse bile bu katman önbellekten gelir, build hızlanır
COPY requirements.txt .
RUN pip install -r requirements.txt

# Uygulama kodu: sahibi appuser, okuma izinleri açık (yerel dosya izinlerinden bağımsız)
COPY --chown=appuser:appuser --chmod=755 src ./src
USER appuser

# Ayarlar ortam değişkenleriyle değiştirilebilir (Render PORT'u kendisi verir)
ENV DB_PATH=/app/data/kargo.db \
    PORT=8000

EXPOSE 8000

# Docker, uygulamanın ayakta olup olmadığını 30 saniyede bir kontrol eder
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/health', timeout=2)" || exit 1

CMD ["sh", "-c", "exec uvicorn app.main:app --app-dir src --host 0.0.0.0 --port ${PORT} --no-access-log"]
