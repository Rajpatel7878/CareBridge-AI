import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_version: str
    environment: str
    debug: bool
    log_level: str


def load_settings() -> Settings:
    return Settings(
        app_name=os.getenv("APP_NAME", "CareBridge AI"),
        app_version=os.getenv("APP_VERSION", "0.1.0"),
        environment=os.getenv("ENVIRONMENT", "development"),
        debug=os.getenv("DEBUG", "false").lower() in {"true", "1", "yes"},
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
    )


settings = load_settings()
