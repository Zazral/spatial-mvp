CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS spatial_objects (
    id SERIAL PRIMARY KEY,
    object_id VARCHAR(255) NOT NULL UNIQUE,
    object_type VARCHAR(100) NOT NULL,
    source_name VARCHAR(255) NOT NULL,
    properties JSONB,
    geometry GEOMETRY(GEOMETRY, 4326) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_spatial_objects_geom
ON spatial_objects
USING GIST (geometry);

CREATE INDEX IF NOT EXISTS idx_spatial_objects_type
ON spatial_objects (object_type);