-- S003: tekst należy do próbki, a zgoda jest zapisywana przy wysyłce.
ALTER TABLE texts ADD length text NOT NULL DEFAULT 'medium', ADD offered_at timestamptz;
ALTER TABLE texts ALTER length DROP DEFAULT;
DROP INDEX texts_uses_id_idx;
CREATE INDEX ON texts (length, uses, offered_at NULLS FIRST, id);

DROP TABLE skips;
ALTER TABLE writers DROP text_id, DROP assigned_at, DROP consent_version;
ALTER TABLE writers RENAME consented_at TO created_at;

CREATE TABLE drafts (
    id uuid PRIMARY KEY,
    text_id bigint NOT NULL REFERENCES texts,
    created_at timestamptz NOT NULL DEFAULT now(),
    photo bytea,
    width int,
    height int,
    paired_at timestamptz
);
