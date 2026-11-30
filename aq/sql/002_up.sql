CREATE TABLE operations_audit (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    actor text NOT NULL DEFAULT session_user,
    action text NOT NULL CHECK (action IN ('replay', 'promote', 'rollback')),
    target text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
