import sqlite3
from pathlib import Path
from contextlib import contextmanager
from typing import Any

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "db" / "lumi_adaptive.db"


class CatalogRepository:
    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    @contextmanager
    def _connection(self):
        conn = self._connect()
        try:
            yield conn
        finally:
            conn.close()

    def list_activities(self) -> list[dict[str, Any]]:
        with self._connection() as conn:
            rows = conn.execute(
                """
                SELECT activity_id, activity_code, title, activity_nature, default_pace
                FROM activities
                WHERE is_active = 1
                ORDER BY activity_id
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def list_stories_by_activity(self, activity_code: str) -> list[dict[str, Any]]:
        with self._connection() as conn:
            rows = conn.execute(
                """
                SELECT s.story_id, s.story_code, s.title
                FROM stories s
                JOIN activities a ON a.activity_id = s.activity_id
                WHERE a.activity_code = ? AND a.is_active = 1 AND s.is_active = 1
                ORDER BY s.story_id
                """,
                (activity_code,),
            ).fetchall()
            return [dict(r) for r in rows]

    def list_characters(self) -> list[dict[str, Any]]:
        with self._connection() as conn:
            rows = conn.execute(
                """
                SELECT character_id, character_code, display_name, xr_model_key, voice_key, palette_key
                FROM characters
                ORDER BY display_name
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def list_selectable(self, kind: str, activity_code: str | None = None) -> list[dict[str, Any]]:
        """Load selector choices from catalog tables, never from application fixtures."""
        with self._connection() as conn:
            if kind == "stories":
                query = """SELECT s.story_id, s.story_code, s.title, a.activity_code
                           FROM stories s JOIN activities a ON a.activity_id=s.activity_id
                           WHERE s.is_active=1 AND a.is_active=1"""
                params: tuple[str, ...] = ()
                if activity_code is not None:
                    query += " AND a.activity_code=?"
                    params = (activity_code,)
                query += " ORDER BY s.story_id"
            elif kind == "characters":
                query = """SELECT character_id, character_code, display_name, xr_model_key, voice_key, palette_key
                           FROM characters ORDER BY display_name"""
                params = ()
            else:
                raise ValueError(f"Unsupported catalog selector: {kind}")
            return [dict(row) for row in conn.execute(query, params).fetchall()]

    def catalog_init(self) -> dict[str, Any]:
        activities = self.list_activities()
        from vision.activities.registry import build_registry

        registry = build_registry()
        return {
            "activities": [dict(activity, options=registry.options_for(activity, self)) for activity in activities],
            "characters": self.list_characters(),
        }

    def resolve_qr_payload(self, qr_payload: str) -> dict[str, Any] | None:
        with self._connection() as conn:
            page = conn.execute(
                """
                SELECT
                    sp.page_id,
                    sp.qr_payload,
                    sp.page_number,
                    sp.audio_track_key,
                    sp.xr_scene_key,
                    s.story_code,
                    s.title AS story_title,
                    a.activity_code,
                    a.title AS activity_title,
                    a.activity_nature,
                    a.default_pace AS activity_pace,
                    dc.character_code AS default_character_code
                FROM story_pages sp
                JOIN stories s ON s.story_id = sp.story_id
                JOIN activities a ON a.activity_id = s.activity_id
                LEFT JOIN characters dc ON dc.character_id = sp.default_character_id
                WHERE sp.qr_payload = ? AND a.is_active = 1 AND s.is_active = 1
                """,
                (qr_payload,),
            ).fetchone()

            if not page:
                return None

            chars = conn.execute(
                """
                SELECT c.character_code, c.display_name, c.xr_model_key, c.voice_key, c.palette_key
                FROM page_characters pc
                JOIN characters c ON c.character_id = pc.character_id
                WHERE pc.page_id = ?
                ORDER BY pc.sort_order, c.character_id
                """,
                (page["page_id"],),
            ).fetchall()

            data = dict(page)
            data["available_characters"] = [dict(c) for c in chars]
            return data

    def get_child_by_band(self, band_uid: str) -> dict[str, Any] | None:
        with self._connection() as conn:
            row = conn.execute(
                """
                SELECT ld.band_uid, cp.*
                FROM lumiband_devices ld
                JOIN child_profiles cp ON cp.child_id = ld.child_id
                WHERE ld.band_uid = ? AND ld.is_active = 1
                """,
                (band_uid,),
            ).fetchone()
            return dict(row) if row else None

    def log_scan(self, session_uid: str, child: dict[str, Any], band_uid: str, qr_payload: str, page: dict[str, Any]) -> None:
        with self._connection() as conn:
            conn.execute(
                """INSERT INTO session_events
                   (session_uid, child_id, band_uid, qr_payload, activity_code, story_code,
                    selected_character_code, engagement_state, lstm_confidence, adaptive_action,
                    audio_adjusted_pct, brightness_adjusted_pct)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (session_uid, child["child_id"], band_uid, qr_payload, page["activity_code"], page["story_code"],
                 page.get("default_character_code"), "UNKNOWN", 0.0, "PAGE_RESOLVED",
                 child.get("audio_volume_pct"), child.get("max_brightness_pct")),
            )
            conn.commit()
