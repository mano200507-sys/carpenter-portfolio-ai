from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.db import connect_db, init_db
from app.seed import seed_database


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "db": "ok", "version": "0.1.0"}


def test_site_config_exposes_public_fields_only(client: TestClient) -> None:
    resp = client.get("/api/site-config")
    assert resp.status_code == 200
    data = resp.json()
    assert data["business_name"] == "Test Carpentry"
    assert data["languages"] == ["en", "hi"]
    assert data["pricing_policy"] == "no_quotes"
    assert "ai_provider_api_key" not in data


def test_portfolio_category_filter(client: TestClient) -> None:
    all_resp = client.get("/api/portfolio")
    assert all_resp.status_code == 200
    all_data = all_resp.json()
    assert all_data["total"] == 3

    repairs_resp = client.get("/api/portfolio?category=repairs")
    assert repairs_resp.status_code == 200
    repairs_data = repairs_resp.json()
    assert repairs_data["total"] == 1
    assert repairs_data["items"][0]["category"] == "repairs"

    invalid_resp = client.get("/api/portfolio?category=plumbing")
    assert invalid_resp.status_code == 422


def test_portfolio_not_found_404(client: TestClient) -> None:
    resp = client.get("/api/portfolio/does-not-exist")
    assert resp.status_code == 404
    assert resp.json() == {"detail": "Project not found"}


def test_seed_is_idempotent_and_persists_projects(tmp_path: Path) -> None:
    db_file = str(tmp_path / "seed_test.db")
    init_db(db_file)
    conn = connect_db(db_file)
    try:
        seed_database(conn)
        first_count = conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
        seed_database(conn)
        second_count = conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
        assert first_count == 3
        assert second_count == 3
    finally:
        conn.close()


def test_ai_chat_returns_qualifying_reply(client: TestClient) -> None:
    resp = client.post(
        "/api/ai/chat",
        json={
            "session_id": "sess-001",
            "language": "en",
            "messages": [{"role": "user", "content": "I need a custom wardrobe for my bedroom."}],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "qualifying"
    assert data["handoff_ready"] is False
    assert data["draft_summary"] is None
    assert "proj-002" in data["matched_projects"]


def test_ai_chat_builds_handoff_summary_and_wa_url(
    client: TestClient, test_settings: Settings
) -> None:
    resp = client.post(
        "/api/ai/chat",
        json={
            "session_id": "sess-002",
            "language": "en",
            "messages": [
                {"role": "user", "content": "I need a 3-door bedroom wardrobe next month."},
            ],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "completed"
    assert data["handoff_ready"] is True
    assert data["draft_summary"] is not None
    assert "Home Interiors" in data["draft_summary"]
    assert data["whatsapp_url"].startswith("https://wa.me/919999999999?text=")

    # Confirm no raw message PII is logged in inquiry_logs
    conn = connect_db(test_settings.database_path)
    try:
        cols = [row[1] for row in conn.execute("PRAGMA table_info(inquiry_logs)").fetchall()]
        assert "message" not in cols
        assert "customer_name" not in cols
        assert "phone" not in cols
        row = conn.execute("SELECT work_category, handoff_ready FROM inquiry_logs").fetchone()
        assert row["work_category"] == "home_interiors"
        assert row["handoff_ready"] == 1
    finally:
        conn.close()


def test_ai_never_quotes_prices_under_no_quotes_policy(client: TestClient) -> None:
    resp = client.post(
        "/api/ai/chat",
        json={
            "session_id": "sess-price",
            "language": "en",
            "messages": [{"role": "user", "content": "How much does a teak dining table cost?"}],
        },
    )
    assert resp.status_code == 200
    reply = resp.json()["reply"]
    assert "can't quote prices" in reply.lower()
    assert "₹" not in reply
    assert "$" not in reply


def test_ai_chat_rejects_unsupported_language(client: TestClient) -> None:
    resp = client.post(
        "/api/ai/chat",
        json={
            "session_id": "sess-lang",
            "language": "fr",
            "messages": [{"role": "user", "content": "Bonjour"}],
        },
    )
    assert resp.status_code == 422


def test_ai_chat_validation_422(client: TestClient) -> None:
    resp = client.post(
        "/api/ai/chat",
        json={
            "session_id": "sess-bad",
            "language": "en",
            "messages": [{"role": "user", "content": "x" * 801}],
        },
    )
    assert resp.status_code == 422


def test_ai_chat_rate_limit_429(client: TestClient) -> None:
    payload = {
        "session_id": "sess-rl",
        "language": "en",
        "messages": [{"role": "user", "content": "Hello"}],
    }
    statuses = [client.post("/api/ai/chat", json=payload).status_code for _ in range(6)]
    assert statuses[:5] == [200, 200, 200, 200, 200]
    assert statuses[5] == 429


def test_ai_chat_rejects_blank_message_and_tracks_forwarded_ip(client: TestClient) -> None:
    blank_resp = client.post(
        "/api/ai/chat",
        json={
            "session_id": "sess-blank",
            "language": "en",
            "messages": [{"role": "user", "content": "   "}],
        },
    )
    assert blank_resp.status_code == 422

    payload = {
        "session_id": "sess-ip",
        "language": "en",
        "messages": [{"role": "user", "content": "Hello"}],
    }
    ip1_statuses = [
        client.post("/api/ai/chat", json=payload, headers={"X-Real-IP": "10.0.0.1"}).status_code
        for _ in range(6)
    ]
    assert ip1_statuses[:5] == [200, 200, 200, 200, 200]
    assert ip1_statuses[5] == 429
    # Different real client IP gets its own bucket behind Nginx
    assert (
        client.post("/api/ai/chat", json=payload, headers={"X-Real-IP": "10.0.0.2"}).status_code
        == 200
    )


def test_portfolio_rejects_unsupported_language(client: TestClient) -> None:
    assert client.get("/api/portfolio?lang=fr").status_code == 422
    assert client.get("/api/portfolio/sample-teak-dining-table?lang=fr").status_code == 422


def test_external_ai_blocks_date_and_word_price_promises(tmp_path: Path) -> None:
    """Prompt 4.2 failing test: external AI leaks word-form prices and bare date promises."""
    from unittest.mock import patch

    db_file = tmp_path / "ext_guard.db"
    cfg = Settings(
        app_env="test",
        database_path=str(db_file),
        business_name="Test Carpentry",
        pricing_policy="no_quotes",
        ai_provider_api_key="test-key",
        ai_provider_base_url="http://mock.invalid",
    )
    from app.main import create_app

    app = create_app(cfg)
    with TestClient(app) as c:
        for leaked in (
            "A custom wardrobe costs ten thousand rupees.",
            "We can deliver this by Friday guaranteed.",
            "Your repair will finish in 3 days.",
        ):
            with patch("app.services.ai_helper._call_external_provider", return_value=leaked):
                resp = c.post(
                    "/api/ai/chat",
                    json={
                        "session_id": "sess-guard",
                        "language": "en",
                        "messages": [{"role": "user", "content": "How much and when?"}],
                    },
                )
            assert resp.status_code == 200
            reply = resp.json()["reply"].lower()
            assert "ten thousand rupees" not in reply
            assert "by friday" not in reply
            assert "in 3 days" not in reply


def test_security_headers_and_untrusted_proxy_ip_ignored(tmp_path: Path) -> None:
    db_file = tmp_path / "sec_headers.db"
    cfg = Settings(
        app_env="test",
        database_path=str(db_file),
        business_name="Test Carpentry",
        ai_rate_limit_per_min=2,
        trusted_proxies=["127.0.0.1"],
    )
    from app.main import create_app

    app = create_app(cfg)
    with TestClient(app) as c:
        health = c.get("/api/health")
        assert health.headers.get("x-content-type-options") == "nosniff"
        assert health.headers.get("x-frame-options") == "DENY"
        assert health.headers.get("referrer-policy") == "no-referrer"

        payload = {
            "session_id": "sess-spoof",
            "language": "en",
            "messages": [{"role": "user", "content": "Hello"}],
        }
        statuses = [
            c.post(
                "/api/ai/chat",
                json=payload,
                headers={"X-Real-IP": f"203.0.113.{i}", "X-Forwarded-For": f"198.51.100.{i}"},
            ).status_code
            for i in range(1, 4)
        ]
        # Untrusted peer cannot spoof IP headers to bypass rate limit
        assert statuses == [200, 200, 429]
