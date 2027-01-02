-- enforcement service schema (excerpt, current production)

CREATE TABLE risk_cases (
    id                       BIGSERIAL PRIMARY KEY,
    driver_id                BIGINT NOT NULL,
    risk_score               NUMERIC(4,2) NOT NULL,
    status                   TEXT NOT NULL DEFAULT 'open',   -- open|pending_explanation|pending_approval|suspended|closed
    explanation_window_hours INTEGER NOT NULL DEFAULT 60,    -- hours the driver has to submit an explanation
    reviewer_id              BIGINT,                         -- nullable: no reviewer decision recorded yet
    detected_at              TIMESTAMPTZ NOT NULL,
    suspended_at             TIMESTAMPTZ
);
