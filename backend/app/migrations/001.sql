CREATE TABLE consents (
    version text PRIMARY KEY,
    content text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE texts (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    content text NOT NULL UNIQUE,
    model text NOT NULL,
    prompt text NOT NULL,
    uses int NOT NULL DEFAULT 0 CHECK (uses >= 0),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON texts (uses, id);

CREATE TABLE writers (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    token_hash bytea NOT NULL UNIQUE,
    consent_version text NOT NULL REFERENCES consents,
    consented_at timestamptz NOT NULL DEFAULT now(),
    text_id bigint REFERENCES texts,
    assigned_at timestamptz
);
CREATE INDEX ON writers (text_id);

CREATE TABLE skips (
    writer_id uuid REFERENCES writers ON DELETE CASCADE,
    text_id bigint REFERENCES texts,
    PRIMARY KEY (writer_id, text_id)
);

CREATE TABLE samples (
    id uuid PRIMARY KEY,
    writer_id uuid NOT NULL REFERENCES writers,
    text_id bigint NOT NULL REFERENCES texts,
    consent_version text NOT NULL REFERENCES consents,
    width int NOT NULL,
    height int NOT NULL,
    bytes int NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON samples (writer_id);
