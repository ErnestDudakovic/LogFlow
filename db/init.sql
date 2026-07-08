CREATE TABLE IF NOT EXISTS logs (
    id          BIGSERIAL PRIMARY KEY,
    event_time  TIMESTAMPTZ NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    service     TEXT NOT NULL,
    host        TEXT NOT NULL,
    level       TEXT NOT NULL,
    message     TEXT NOT NULL,
    meta        JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_logs_event_time ON logs (event_time);
CREATE INDEX IF NOT EXISTS idx_logs_service ON logs (service);
CREATE INDEX IF NOT EXISTS idx_logs_level ON logs (level);

CREATE TABLE IF NOT EXISTS aggregates (
    window_start TIMESTAMPTZ NOT NULL,
    service      TEXT NOT NULL,
    level        TEXT NOT NULL,
    count        BIGINT NOT NULL DEFAULT 0,
    PRIMARY KEY (window_start, service, level)
);

CREATE INDEX IF NOT EXISTS idx_aggregates_window ON aggregates (window_start);
