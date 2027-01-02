-- action service schema (excerpt, current production)

CREATE TABLE rebalance_plans (
    id                        BIGSERIAL PRIMARY KEY,
    zone_id                   BIGINT NOT NULL,
    status                    TEXT NOT NULL DEFAULT 'proposed',  -- proposed|approved|executed|rolled_back|expired
    approval_valid_minutes    INTEGER NOT NULL DEFAULT 45,       -- minutes an approval stays valid
    approved_by               BIGINT,
    approved_at               TIMESTAMPTZ,
    executed_at               TIMESTAMPTZ
);
