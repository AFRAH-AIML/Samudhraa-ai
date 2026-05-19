-- Run once in PostgreSQL after: CREATE DATABASE your_db;
-- Example: psql -U postgres -d argo_db -f scripts/schema_ocean_data.sql

CREATE TABLE IF NOT EXISTS ocean_data (
    id           SERIAL PRIMARY KEY,
    platform_id  VARCHAR(64) NOT NULL,
    date         DATE NOT NULL,
    temperature  DOUBLE PRECISION,
    salinity     DOUBLE PRECISION,
    chlorophyll  DOUBLE PRECISION,
    latitude     DOUBLE PRECISION NOT NULL,
    longitude    DOUBLE PRECISION NOT NULL,
    depth        DOUBLE PRECISION
);

CREATE INDEX IF NOT EXISTS idx_ocean_data_platform ON ocean_data (platform_id);
CREATE INDEX IF NOT EXISTS idx_ocean_data_date ON ocean_data (date);
CREATE INDEX IF NOT EXISTS idx_ocean_data_lat_lon ON ocean_data (latitude, longitude);
