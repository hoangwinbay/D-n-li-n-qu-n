import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str = "Dự án Liên Quân — Auth & Key Server"
    app_version: str = "1.0.0"
    min_client_version: str = "1.0.0"
    target_package: str = "com.garena.game.kgvn"
    target_game_version: str = "1.64.1.14"
    maintenance_mode: bool = False
    maintenance_message: str = ""
    db_path: str = os.getenv("VORTEX_DB_PATH", "vortex_auth.db")
    hmac_secret: str = os.getenv("VORTEX_HMAC_SECRET", "change-me-in-production-hmac-key")
    admin_token: str = os.getenv("VORTEX_ADMIN_TOKEN", "change-me-admin-token")
    turnstile_secret: str = os.getenv("VORTEX_TURNSTILE_SECRET", "")
    # Comma-separated shortener base templates for 2-step flow
    shortener_step1_base: str = os.getenv("VORTEX_STEP1_BASE", "http://127.0.0.1:8000/api/v1/key/mock-shortener")
    shortener_step2_base: str = os.getenv("VORTEX_STEP2_BASE", "http://127.0.0.1:8000/api/v1/key/mock-shortener")
    key_prefix: str = os.getenv("VORTEX_KEY_PREFIX", "VORTEX")


settings = Settings()
