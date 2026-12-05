-- ADR-0003 Selective Dual-Key baseline for Member walking skeleton.
-- Internal BIGINT sequence (INCREMENT BY 50) preserves Hibernate batching;
-- external public_id is server-generated UUIDv7.

CREATE SEQUENCE members_id_seq
    START WITH 1
    INCREMENT BY 50;

CREATE TABLE members (
    id BIGINT PRIMARY KEY DEFAULT nextval('members_id_seq'),
    public_id UUID NOT NULL UNIQUE,
    display_name VARCHAR(80) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);
