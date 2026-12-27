from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

DEFAULT_SEED_PATH = Path(__file__).resolve().parent.parent / "seed" / "content.json"
ALLOWED_CATEGORIES = frozenset({"custom_furniture", "home_interiors", "repairs"})


def load_seed_payload(seed_path: Path = DEFAULT_SEED_PATH) -> dict[str, Any]:
    with seed_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def seed_database(conn: sqlite3.Connection, seed_path: Path = DEFAULT_SEED_PATH) -> tuple[int, int]:
    """Idempotently upsert services and projects from JSON seed file."""
    payload = load_seed_payload(seed_path)
    now = datetime.now(UTC).isoformat()

    services = payload.get("services", [])
    projects = payload.get("projects", [])

    for svc in services:
        if svc["id"] not in ALLOWED_CATEGORIES:
            raise ValueError(f"Invalid service category: {svc['id']}")
        conn.execute(
            """
            INSERT INTO services (
                id, name_en, name_local, description_en, description_local, sort_order
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name_en = excluded.name_en,
                name_local = excluded.name_local,
                description_en = excluded.description_en,
                description_local = excluded.description_local,
                sort_order = excluded.sort_order
            """,
            (
                svc["id"],
                svc["name_en"],
                svc.get("name_local"),
                svc["description_en"],
                svc.get("description_local"),
                int(svc.get("sort_order", 0)),
            ),
        )

    for proj in projects:
        if proj["category"] not in ALLOWED_CATEGORIES:
            raise ValueError(f"Invalid project category: {proj['category']}")
        gallery_json = json.dumps(proj.get("gallery_urls") or [proj["cover_image_url"]])
        conn.execute(
            """
            INSERT INTO projects (
                id, slug, category, title_en, title_local, summary_en, summary_local,
                location_area, completion_label, cover_image_url, gallery_json,
                featured, published, sort_order, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                slug = excluded.slug,
                category = excluded.category,
                title_en = excluded.title_en,
                title_local = excluded.title_local,
                summary_en = excluded.summary_en,
                summary_local = excluded.summary_local,
                location_area = excluded.location_area,
                completion_label = excluded.completion_label,
                cover_image_url = excluded.cover_image_url,
                gallery_json = excluded.gallery_json,
                featured = excluded.featured,
                published = excluded.published,
                sort_order = excluded.sort_order,
                updated_at = excluded.updated_at
            """,
            (
                proj["id"],
                proj["slug"],
                proj["category"],
                proj["title_en"],
                proj.get("title_local"),
                proj["summary_en"],
                proj.get("summary_local"),
                proj.get("location_area"),
                proj.get("completion_label"),
                proj["cover_image_url"],
                gallery_json,
                1 if proj.get("featured") else 0,
                1 if proj.get("published", True) else 0,
                int(proj.get("sort_order", 0)),
                proj.get("updated_at") or now,
            ),
        )

    conn.commit()
    return len(services), len(projects)


if __name__ == "__main__":
    from app.config import load_settings
    from app.db import connect_db, init_db

    cfg = load_settings()
    init_db(cfg.database_path)
    connection = connect_db(cfg.database_path)
    try:
        svc_count, proj_count = seed_database(connection)
        print(f"Seeded {svc_count} services and {proj_count} projects into {cfg.database_path}")
    finally:
        connection.close()
