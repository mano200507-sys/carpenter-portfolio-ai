from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    db_file = tmp_path / "test_carpenter.db"
    return Settings(
        app_env="test",
        app_version="0.1.0",
        database_path=str(db_file),
        business_name="Test Carpentry",
        service_area="Test City",
        whatsapp_number="919999999999",
        phone_number="+919999999999",
        regional_lang="hi",
        pricing_policy="no_quotes",
        ai_provider_api_key="",
        ai_provider_base_url="",
        ai_rate_limit_per_min=5,
        cors_origins=["http://localhost:5173"],
        trusted_proxies=["testclient"],
    )


@pytest.fixture()
def client(test_settings: Settings) -> Generator[TestClient, None, None]:
    app = create_app(test_settings)
    with TestClient(app) as test_client:
        yield test_client
