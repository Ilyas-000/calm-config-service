CREATE TABLE IF NOT EXISTS configurations (
    id          SERIAL      PRIMARY KEY,
    service     TEXT        NOT NULL,
    version     INTEGER     NOT NULL,
    payload     JSONB       NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (service, version)
);

CREATE INDEX IF NOT EXISTS idx_configs_service_created
    ON configurations (service, created_at DESC);
