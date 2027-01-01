import ipaddress
import json
import sqlite3
import uuid
from collections.abc import AsyncGenerator, Generator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import Settings, load_settings
from app.db import connect_db, init_db
from app.schemas import (
    CategoryFilter,
    ChatRequest,
    ChatResponse,
    HealthResponse,
    PortfolioResponse,
    ProjectItem,
    SiteConfigResponse,
)
from app.seed import seed_database
from app.services.ai_helper import AIProviderUnavailableError, run_ai_helper
from app.services.rate_limit import SlidingWindowRateLimiter

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"


def get_db(request: Request) -> Generator[sqlite3.Connection, None, None]:
    conn = connect_db(request.app.state.settings.database_path)
    try:
        yield conn
    finally:
        conn.close()


def _is_trusted_proxy(peer_host: str, trusted_proxies: list[str]) -> bool:
    if peer_host in trusted_proxies:
        return True
    try:
        peer_ip = ipaddress.ip_address(peer_host)
    except ValueError:
        return False
    for entry in trusted_proxies:
        try:
            if "/" in entry:
                if peer_ip in ipaddress.ip_network(entry, strict=False):
                    return True
            elif peer_ip == ipaddress.ip_address(entry):
                return True
        except ValueError:
            continue
    return False


def _extract_client_ip(request: Request, trusted_proxies: list[str]) -> str:
    peer_host = request.client.host if request.client else "unknown"
    if not _is_trusted_proxy(peer_host, trusted_proxies):
        return peer_host

    real_ip = request.headers.get("x-real-ip", "").strip()
    if real_ip:
        try:
            return str(ipaddress.ip_address(real_ip))
        except ValueError:
            pass

    forwarded_raw = request.headers.get("x-forwarded-for", "").strip()
    if forwarded_raw:
        # Take the rightmost hop appended by the trusted proxy,
        # never the client-controlled first entry.
        candidate = forwarded_raw.split(",")[-1].strip()
        try:
            return str(ipaddress.ip_address(candidate))
        except ValueError:
            pass

    return peer_host


def _row_to_project(row: sqlite3.Row, lang: str) -> ProjectItem:
    use_local = lang != "en"
    title = row["title_local"] if use_local and row["title_local"] else row["title_en"]
    summary = row["summary_local"] if use_local and row["summary_local"] else row["summary_en"]
    gallery_urls = (
        json.loads(row["gallery_json"]) if row["gallery_json"] else [row["cover_image_url"]]
    )
    return ProjectItem(
        id=row["id"],
        slug=row["slug"],
        category=row["category"],
        title=title,
        summary=summary,
        location_area=row["location_area"],
        completion_label=row["completion_label"],
        cover_image_url=row["cover_image_url"],
        gallery_urls=gallery_urls,
        featured=bool(row["featured"]),
    )


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    settings = custom_settings or load_settings()
    rate_limiter = SlidingWindowRateLimiter(max_requests=settings.ai_rate_limit_per_min)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
        init_db(settings.database_path)
        conn = connect_db(settings.database_path)
        try:
            seed_database(conn)
        finally:
            conn.close()
        yield

    app = FastAPI(
        title="Carpenter Portfolio & AI Inquiry API",
        version=settings.app_version,
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.rate_limiter = rate_limiter

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        return response

    if MEDIA_DIR.exists():
        app.mount("/media", StaticFiles(directory=str(MEDIA_DIR)), name="media")

    @app.get("/api/health", response_model=HealthResponse)
    def health(conn: Annotated[sqlite3.Connection, Depends(get_db)]) -> HealthResponse:
        try:
            conn.execute("SELECT 1;").fetchone()
        except sqlite3.Error as exc:
            raise HTTPException(
                status_code=503,
                detail="Database unavailable",
            ) from exc
        return HealthResponse(status="ok", db="ok", version=app.state.settings.app_version)

    @app.get("/api/site-config", response_model=SiteConfigResponse)
    def site_config() -> SiteConfigResponse:
        cfg: Settings = app.state.settings
        return SiteConfigResponse(
            business_name=cfg.business_name,
            service_area=cfg.service_area,
            whatsapp_number=cfg.whatsapp_number,
            phone_number=cfg.phone_number,
            languages=cfg.supported_languages,
            pricing_policy=cfg.pricing_policy,
        )

    @app.get("/api/portfolio", response_model=PortfolioResponse)
    def list_portfolio(
        conn: Annotated[sqlite3.Connection, Depends(get_db)],
        category: Annotated[CategoryFilter, Query()] = "all",
        lang: Annotated[str, Query(min_length=2, max_length=16)] = "en",
    ) -> PortfolioResponse:
        cfg: Settings = app.state.settings
        normalized_lang = lang.strip().lower()
        if normalized_lang not in cfg.supported_languages:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Unsupported language '{normalized_lang}'. "
                    f"Allowed: {', '.join(cfg.supported_languages)}"
                ),
            )
        if category == "all":
            rows = conn.execute(
                """
                SELECT * FROM projects
                WHERE published = 1
                ORDER BY featured DESC, sort_order ASC, id ASC
                """
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM projects
                WHERE published = 1 AND category = ?
                ORDER BY featured DESC, sort_order ASC, id ASC
                """,
                (category,),
            ).fetchall()
        items = [_row_to_project(row, normalized_lang) for row in rows]
        return PortfolioResponse(items=items, total=len(items))

    @app.get("/api/portfolio/{slug}", response_model=ProjectItem)
    def get_project(
        slug: str,
        conn: Annotated[sqlite3.Connection, Depends(get_db)],
        lang: Annotated[str, Query(min_length=2, max_length=16)] = "en",
    ) -> ProjectItem:
        cfg: Settings = app.state.settings
        normalized_lang = lang.strip().lower()
        if normalized_lang not in cfg.supported_languages:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Unsupported language '{normalized_lang}'. "
                    f"Allowed: {', '.join(cfg.supported_languages)}"
                ),
            )
        row = conn.execute(
            "SELECT * FROM projects WHERE slug = ? AND published = 1",
            (slug,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Project not found")
        return _row_to_project(row, normalized_lang)

    @app.post("/api/ai/chat", response_model=ChatResponse)
    def ai_chat(
        payload: ChatRequest,
        request: Request,
        conn: Annotated[sqlite3.Connection, Depends(get_db)],
    ) -> ChatResponse | JSONResponse:
        cfg: Settings = app.state.settings
        client_ip = _extract_client_ip(request, cfg.trusted_proxies)
        if not app.state.rate_limiter.allow(client_ip):
            return JSONResponse(
                status_code=429,
                content={
                    "detail": (
                        "Too many requests. Please wait a moment or reach out "
                        "directly on WhatsApp or Call."
                    )
                },
            )

        lang = payload.language.strip().lower()
        if lang not in cfg.supported_languages:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Unsupported language '{lang}'. "
                    f"Allowed: {', '.join(cfg.supported_languages)}"
                ),
            )

        try:
            response, detected_category = run_ai_helper(conn, payload.messages, lang, cfg)
        except AIProviderUnavailableError as exc:
            raise HTTPException(
                status_code=503,
                detail=(
                    "AI helper is temporarily unavailable. "
                    "Please use WhatsApp or Call directly."
                ),
            ) from exc

        # Store anonymous metadata only (never raw customer messages, names, or addresses).
        conn.execute(
            """
            INSERT INTO inquiry_logs (
                id, session_id, language, work_category, handoff_ready, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                payload.session_id,
                lang,
                detected_category,
                1 if response.handoff_ready else 0,
                datetime.now(UTC).isoformat(),
            ),
        )
        conn.commit()
        return response

    return app


app = create_app()
