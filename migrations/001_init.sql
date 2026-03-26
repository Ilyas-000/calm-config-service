CREATE TABLE IF NOT EXISTS configurations (
    service     TEXT        NOT NULL,
    version     INTEGER     NOT NULL,
    payload     JSONB       NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (service, version)
);

CREATE INDEX IF NOT EXISTS idx_configs_service_created
    ON configurations (service, created_at DESC);
