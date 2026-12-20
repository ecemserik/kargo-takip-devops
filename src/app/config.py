"""Uygulama ayarları.

12-Factor App ilkesine göre yapılandırma koddan ayrıdır ve ortam değişkenlerinden
okunur. Aynı Docker imajı yerelde, CI'da ve Render'da yalnızca bu değişkenler
değiştirilerek farklı davranır.

Geçersiz bir değer verilirse uygulama açılışta hata verip durur (fail-fast);
yanlış yapılandırmayla sessizce çalışmaktansa deploy'un hemen kırılması tercih edilir.

Not: DB_PATH, testlerde kolayca değiştirilebilmesi için app.database içinde okunur.
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass

VALID_ENVS = ("development", "test", "production")
VALID_LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")

_TRUE = {"1", "true", "yes", "on", "evet"}
_FALSE = {"0", "false", "no", "off", "hayir", "hayır"}


@dataclass(frozen=True)
class Settings:
    app_env: str
    log_level: str
    seed_data: bool
    git_commit: str = "yerel"


def parse_bool(name: str, value: str) -> bool:
    normalized = value.strip().lower()
    if normalized in _TRUE:
        return True
    if normalized in _FALSE:
        return False
    raise ValueError(f"{name} için geçersiz değer: {value!r} (true/false bekleniyor)")


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    env = os.environ if environ is None else environ

    app_env = env.get("APP_ENV", "development").strip().lower()
    if app_env not in VALID_ENVS:
        raise ValueError(
            f"APP_ENV için geçersiz değer: {app_env!r} (izin verilen: {', '.join(VALID_ENVS)})"
        )

    log_level = env.get("LOG_LEVEL", "INFO").strip().upper()
    if log_level not in VALID_LOG_LEVELS:
        raise ValueError(
            f"LOG_LEVEL için geçersiz değer: {log_level!r} "
            f"(izin verilen: {', '.join(VALID_LOG_LEVELS)})"
        )

    seed_data = parse_bool("SEED_DATA", env.get("SEED_DATA", "true"))

    # Çalışan kodun hangi commit'ten geldiği. Render bunu RENDER_GIT_COMMIT ile
    # kendisi verir; CD hattı deploy sonrası doğru sürümün canlıda olduğunu
    # /health cevabındaki bu alanla doğrular.
    commit = (env.get("RENDER_GIT_COMMIT") or env.get("GIT_COMMIT") or "").strip()
    git_commit = commit[:7] if commit else "yerel"

    return Settings(
        app_env=app_env, log_level=log_level, seed_data=seed_data, git_commit=git_commit
    )
