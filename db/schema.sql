CREATE TABLE IF NOT EXISTS child_profiles (
    child_id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    child_code               TEXT NOT NULL UNIQUE,
    display_alias            TEXT NOT NULL,
    age_years                INTEGER NOT NULL,
    auditory_sensitivity     INTEGER NOT NULL DEFAULT 3 CHECK (auditory_sensitivity BETWEEN 1 AND 5),
    visual_sensitivity       INTEGER NOT NULL DEFAULT 3 CHECK (visual_sensitivity BETWEEN 1 AND 5),
    tactile_sensitivity      INTEGER NOT NULL DEFAULT 3 CHECK (tactile_sensitivity BETWEEN 1 AND 5),
    auditory_profile         TEXT NOT NULL DEFAULT 'TYPICAL', -- HYPO | TYPICAL | HYPER
    visual_profile           TEXT NOT NULL DEFAULT 'TYPICAL', -- HYPO | TYPICAL | HYPER
    tactile_profile          TEXT NOT NULL DEFAULT 'TYPICAL', -- HYPO | TYPICAL | HYPER
    preferred_pace           TEXT NOT NULL DEFAULT 'NORMAL',  -- SLOW | NORMAL | FAST
    audio_volume_pct         INTEGER NOT NULL DEFAULT 60 CHECK (audio_volume_pct BETWEEN 0 AND 100),
    max_brightness_pct       INTEGER NOT NULL DEFAULT 70 CHECK (max_brightness_pct BETWEEN 10 AND 100),
    preferred_colors         TEXT NOT NULL DEFAULT 'PASTEL',
    communication_mode       TEXT NOT NULL DEFAULT 'VERBAL',
    avoids_sudden_sounds     INTEGER NOT NULL DEFAULT 1,
    calming_trigger          TEXT,
    therapeutic_goal         TEXT,
    created_at               TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS lumiband_devices (
    band_id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    band_uid                 TEXT NOT NULL UNIQUE,
    child_id                 INTEGER NOT NULL REFERENCES child_profiles(child_id),
    ir_marker_code           TEXT NOT NULL,
    is_active                INTEGER NOT NULL DEFAULT 1,
    assigned_at              TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Top-level Activity (defines therapeutic/interaction nature)
CREATE TABLE IF NOT EXISTS activities (
    activity_id              INTEGER PRIMARY KEY AUTOINCREMENT,
    activity_code            TEXT NOT NULL UNIQUE,          -- e.g. ACT_SENSORY_REG
    title                    TEXT NOT NULL,
    activity_nature          TEXT NOT NULL,                 -- SENSORY_REG | SOCIAL_COMM | FINE_MOTOR | COGNITIVE_FLEX
    default_pace             TEXT NOT NULL DEFAULT 'SLOW',  -- SLOW | NORMAL | FAST
    is_active                INTEGER NOT NULL DEFAULT 1
);

-- Stories belong to an Activity
CREATE TABLE IF NOT EXISTS stories (
    story_id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    activity_id              INTEGER NOT NULL REFERENCES activities(activity_id),
    story_code               TEXT NOT NULL UNIQUE,
    title                    TEXT NOT NULL,
    is_active                INTEGER NOT NULL DEFAULT 1
);

-- Reusable Character catalog across stories/activities
CREATE TABLE IF NOT EXISTS characters (
    character_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    character_code           TEXT NOT NULL UNIQUE,
    display_name             TEXT NOT NULL,
    xr_model_key             TEXT NOT NULL,
    voice_key                TEXT NOT NULL,
    palette_key              TEXT NOT NULL DEFAULT 'PASTEL'
);

CREATE TABLE IF NOT EXISTS story_pages (
    page_id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    story_id                 INTEGER NOT NULL REFERENCES stories(story_id),
    qr_payload               TEXT NOT NULL UNIQUE,
    page_number              INTEGER NOT NULL,
    default_character_id     INTEGER REFERENCES characters(character_id),
    audio_track_key          TEXT NOT NULL,
    xr_scene_key             TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS page_characters (
    page_id                  INTEGER NOT NULL REFERENCES story_pages(page_id) ON DELETE CASCADE,
    character_id             INTEGER NOT NULL REFERENCES characters(character_id),
    sort_order               INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (page_id, character_id)
);

CREATE TABLE IF NOT EXISTS session_events (
    event_id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    session_uid              TEXT NOT NULL,
    child_id                 INTEGER NOT NULL REFERENCES child_profiles(child_id),
    band_uid                 TEXT NOT NULL,
    qr_payload               TEXT NOT NULL,
    activity_code            TEXT,
    story_code               TEXT,
    selected_character_code  TEXT,
    engagement_state         TEXT NOT NULL,
    lstm_confidence          REAL NOT NULL DEFAULT 0.0,
    adaptive_action          TEXT NOT NULL,
    audio_adjusted_pct       INTEGER,
    brightness_adjusted_pct  INTEGER,
    recorded_at              TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_events_child_time ON session_events(child_id, recorded_at);
CREATE INDEX IF NOT EXISTS idx_stories_activity ON stories(activity_id, is_active);
CREATE INDEX IF NOT EXISTS idx_pages_story ON story_pages(story_id, page_number);
