import sqlite3
from pathlib import Path
from typing import Any

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "db" / "lumi_adaptive.db"


class CatalogRepository:
    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def list_activities(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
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
        with self._connect() as conn:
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
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT character_id, character_code, display_name, xr_model_key, voice_key, palette_key
                FROM characters
                ORDER BY display_name
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def resolve_qr_payload(self, qr_payload: str) -> dict[str, Any] | None:
        with self._connect() as conn:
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
        with self._connect() as conn:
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
