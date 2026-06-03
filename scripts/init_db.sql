-- Run automatically by Docker postgres on first start
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Hospitals table with PostGIS geometry
CREATE TABLE IF NOT EXISTS hospitals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL,
    address TEXT,
    phone TEXT,
    lat DOUBLE PRECISION NOT NULL,
    lng DOUBLE PRECISION NOT NULL,
    geom GEOMETRY(Point, 4326) GENERATED ALWAYS AS (ST_SetSRID(ST_MakePoint(lng, lat), 4326)) STORED,
    trauma_level TEXT CHECK (trauma_level IN ('level1', 'level2', 'level3', 'clinic')),
    has_blood_bank BOOLEAN DEFAULT FALSE,
    has_icu BOOLEAN DEFAULT FALSE,
    state TEXT,
    city TEXT,
    country TEXT DEFAULT 'India',
    source TEXT DEFAULT 'manual',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS hospitals_geom_idx ON hospitals USING GIST (geom);
CREATE INDEX IF NOT EXISTS hospitals_trauma_idx ON hospitals (trauma_level);

-- Incidents table
CREATE TABLE IF NOT EXISTS incidents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id TEXT NOT NULL,
    channel TEXT,
    language TEXT DEFAULT 'en',
    location_raw TEXT,
    lat DOUBLE PRECISION,
    lng DOUBLE PRECISION,
    urgency TEXT,
    injuries JSONB DEFAULT '[]',
    hospital_dispatched TEXT,
    ambulance_eta_minutes INTEGER,
    police_notified BOOLEAN DEFAULT FALSE,
    family_notified BOOLEAN DEFAULT FALSE,
    stabilized_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS incidents_user_idx ON incidents (user_id);
CREATE INDEX IF NOT EXISTS incidents_created_idx ON incidents (created_at DESC);
