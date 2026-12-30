-- S005: panel admina. Rola „admin” czyta próbki, a zapisuje tylko logowania i sesje.
CREATE TABLE admins (
    id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    login text NOT NULL UNIQUE,
    password_salt bytea NOT NULL,
    password_hash bytea NOT NULL,
    totp_salt bytea NOT NULL,
    totp_step bigint NOT NULL DEFAULT 0
);

CREATE TABLE admin_sessions (
    token_hash bytea PRIMARY KEY,
    admin_id int NOT NULL REFERENCES admins ON DELETE CASCADE,
    expires_at timestamptz NOT NULL
);

CREATE TABLE admin_logins (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    login text,
    ip inet,
    result text NOT NULL CHECK (result IN ('ok', 'failed', 'locked'))
);
CREATE INDEX ON admin_logins (created_at);

DO $$ BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'admin') THEN
        CREATE ROLE admin LOGIN;
    END IF;
END $$;
GRANT SELECT ON texts, samples, admins, admin_sessions, admin_logins TO admin;
GRANT SELECT (id, created_at) ON writers TO admin;
GRANT UPDATE (totp_step) ON admins TO admin;
GRANT INSERT, DELETE ON admin_sessions TO admin;
GRANT INSERT ON admin_logins TO admin;
