# Lumi backend setup and repository notes

## Backend setup

From the repository root in PowerShell, use the project virtual environment:

```powershell
.venv\Scripts\python.exe -m pip install -r vision\requirements.txt
.venv\Scripts\python.exe -m vision.init_db
.venv\Scripts\python.exe -m vision.ws_server
```

The service listens on `ws://localhost:8765`. It sends `CATALOG_INIT` on connection and accepts `SELECT_BAND`, `SCAN_QR`, and `PING`. Add activities, stories, pages, and reusable characters to SQLite; selector contents are loaded from the catalog at runtime. `db/lumi_adaptive.db` is ignored by Git.

## Repository status

- `vision/` contains the SQLite repository, activity nature registry, database initializer, and WebSocket service.
- `ai/` currently has no tracked pipeline or model files.
- `docs/` contains setup notes; research and experiment documentation still needs to be added.
- `xr-web/` is a Vue 3 starter. Keep WebSocket and XR rendering code in this directory; Three.js/WebXR integration and UI wiring are separate from the Python backend.
- `xr-web/src/composables/websocket.ts` is the intended socket client location.

The schema keeps child identity mapped from LumiBand UIDs and stores auditory, visual, and tactile sensitivity profiles. Keep profile payloads limited to the fields the XR client needs.
