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

CREATE TABLE IF NOT EXISTS alert_rules (
    id        SERIAL PRIMARY KEY,
    name      TEXT NOT NULL,
    service   TEXT,
    level     TEXT NOT NULL,
    threshold BIGINT NOT NULL,
    enabled   BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS alert_events (
    id           BIGSERIAL PRIMARY KEY,
    rule_id      INTEGER NOT NULL REFERENCES alert_rules (id),
    window_start TIMESTAMPTZ NOT NULL,
    service      TEXT NOT NULL,
    level        TEXT NOT NULL,
    count        BIGINT NOT NULL,
    triggered_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (rule_id, window_start, service, level)
);

CREATE INDEX IF NOT EXISTS idx_alert_events_time ON alert_events (triggered_at);

INSERT INTO alert_rules (name, service, level, threshold)
SELECT 'Puno grešaka', NULL, 'ERROR', 5
WHERE NOT EXISTS (SELECT 1 FROM alert_rules);
