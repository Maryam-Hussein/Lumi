@'
# Lumi — Adaptive SAR Story XR

Prototype for an adaptive Spatial Augmented Reality (SAR) sensory space for children with autism, using:
- **LumiBand**: reflective IR wristband identifier
- **Vision Bridge (`vision/`)**: QR page detection (`BUBO_HELP_01`) + MediaPipe hand skeleton + WebSocket stream
- **AI Core (`ai/`)**: frame-sequence feature extraction and LSTM engagement classification
- **XR Web (`xr-web/`)**: Vue 3 + TypeScript + Three.js / WebXR character stage
- **Database (`db/`)**: SQLite child sensory profiles, band assignments, and session events

## Structure
- `vision/` — camera bridge, QR codes, session logs, `models/`
- `ai/` — feature pipeline, training scripts, `checkpoints/`
- `xr-web/` — Vue/Three.js/WebXR client and `public/models/`
- `db/` — SQLite schema and seed scripts
- `docs/` — experiment notes and thesis metrics
'@ | Out-File -FilePath README.md -Encoding utf8