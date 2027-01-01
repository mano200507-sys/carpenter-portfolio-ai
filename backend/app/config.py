from __future__ import annotations

import os
from dataclasses import dataclass, field


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    app_env: str = "development"
    app_version: str = "0.1.0"
    database_path: str = "./data/carpenter.db"
    business_name: str = "Placeholder Carpentry"
    service_area: str = "Local City / Service Area (Pending Owner)"
    whatsapp_number: str = "910000000000"
    phone_number: str = "+910000000000"
    regional_lang: str = "hi"
    pricing_policy: str = "no_quotes"
    ai_provider_api_key: str = ""
    ai_provider_base_url: str = ""
    ai_provider_model: str = ""
    ai_rate_limit_per_min: int = 20
    cors_origins: list[str] = field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )
    trusted_proxies: list[str] = field(
        default_factory=lambda: [
            "127.0.0.1",
            "::1",
            "10.0.0.0/8",
            "172.16.0.0/12",
            "192.168.0.0/16",
        ]
    )

    @property
    def supported_languages(self) -> list[str]:
        langs = ["en"]
        reg = self.regional_lang.strip().lower()
        if reg and reg != "en":
            langs.append(reg)
        return langs

    @property
    def whatsapp_digits(self) -> str:
        return "".join(ch for ch in self.whatsapp_number if ch.isdigit())


def load_settings() -> Settings:
    raw_db_url = os.getenv("DATABASE_URL", "").strip()
    if raw_db_url.startswith("sqlite:///"):
        db_path = raw_db_url.removeprefix("sqlite:///")
    elif raw_db_url:
        db_path = raw_db_url
    else:
        db_path = os.getenv("DATABASE_PATH", "./data/carpenter.db").strip()

    rate_raw = os.getenv("AI_RATE_LIMIT_PER_MIN", "20").strip()
    try:
        rate_limit = max(1, int(rate_raw))
    except ValueError:
        rate_limit = 20

    cors_raw = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    proxies_raw = os.getenv(
        "TRUSTED_PROXIES",
        "127.0.0.1,::1,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16",
    )

    return Settings(
        app_env=os.getenv("APP_ENV", "development").strip(),
        app_version=os.getenv("APP_VERSION", "0.1.0").strip(),
        database_path=db_path,
        business_name=os.getenv("BUSINESS_NAME", "Placeholder Carpentry").strip(),
        service_area=os.getenv(
            "SERVICE_AREA", "Local City / Service Area (Pending Owner)"
        ).strip(),
        whatsapp_number=os.getenv("WHATSAPP_NUMBER", "910000000000").strip(),
        phone_number=os.getenv("PHONE_NUMBER", "+910000000000").strip(),
        regional_lang=os.getenv("REGIONAL_LANG", "hi").strip().lower(),
        pricing_policy=os.getenv("PRICING_POLICY", "no_quotes").strip().lower(),
        ai_provider_api_key=os.getenv("AI_PROVIDER_API_KEY", "").strip(),
        ai_provider_base_url=os.getenv("AI_PROVIDER_BASE_URL", "").strip(),
        ai_provider_model=os.getenv("AI_PROVIDER_MODEL", "").strip(),
        ai_rate_limit_per_min=rate_limit,
        cors_origins=_split_csv(cors_raw),
        trusted_proxies=_split_csv(proxies_raw),
    )
