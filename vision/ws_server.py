"""Local Lumi JSON WebSocket bridge (ws://localhost:8765)."""

import asyncio
import json
import uuid
from pathlib import Path
from typing import Any

import websockets

from vision.catalog_repo import CatalogRepository

DEFAULT_DB = Path(__file__).resolve().parent.parent / "db" / "lumi_adaptive.db"


class LumiSocketServer:
    def __init__(self, repo: CatalogRepository | None = None) -> None:
        self.repo = repo or CatalogRepository()
        self.band_uid: str | None = None
        self.child: dict[str, Any] | None = None
        self.session_uid = str(uuid.uuid4())

    async def handle(self, websocket: Any) -> None:
        await websocket.send(json.dumps({"type": "CATALOG_INIT", "payload": self.repo.catalog_init()}))
        async for raw in websocket:
            try:
                message = json.loads(raw)
                response = self.process(message)
            except (ValueError, TypeError, KeyError) as exc:
                response = {"type": "ERROR", "error": str(exc)}
            await websocket.send(json.dumps(response))

    def process(self, message: dict[str, Any]) -> dict[str, Any]:
        kind = message.get("type")
        payload = message.get("payload") or {}
        if kind == "PING":
            return {"type": "PONG", "payload": payload}
        if kind == "SELECT_BAND":
            uid = payload.get("band_uid") or payload.get("uid")
            if not uid:
                raise ValueError("SELECT_BAND requires payload.band_uid")
            child = self.repo.get_child_by_band(str(uid))
            if child is None:
                return {"type": "CHILD_PROFILE", "payload": {"found": False, "band_uid": uid}}
            self.band_uid, self.child = str(uid), child
            self.session_uid = str(uuid.uuid4())
            return {"type": "CHILD_PROFILE", "payload": {"found": True, "profile": child}}
        if kind == "SCAN_QR":
            qr = payload.get("qr_payload") or payload.get("payload")
            if not qr:
                raise ValueError("SCAN_QR requires payload.qr_payload")
            page = self.repo.resolve_qr_payload(str(qr))
            if page is None:
                return {"type": "PAGE_RESOLVED", "payload": {"found": False, "qr_payload": qr}}
            if self.child is not None and self.band_uid is not None:
                self.repo.log_scan(self.session_uid, self.child, self.band_uid, str(qr), page)
            return {"type": "PAGE_RESOLVED", "payload": {"found": True, "page": page}}
        raise ValueError(f"Unknown message type: {kind}")


async def serve(host: str = "localhost", port: int = 8765, db_path: Path = DEFAULT_DB) -> None:
    async def handle_client(websocket: Any) -> None:
        await LumiSocketServer(CatalogRepository(db_path)).handle(websocket)

    async with websockets.serve(handle_client, host, port):
        print(f"Lumi WebSocket listening on ws://{host}:{port}")
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(serve())
