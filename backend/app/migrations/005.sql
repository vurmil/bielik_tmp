-- S014: styl tekstu. Dotychczasowe teksty są zwykłe.
ALTER TABLE texts ADD style text NOT NULL DEFAULT 'normal';
ALTER TABLE texts ALTER style DROP DEFAULT;
DROP INDEX texts_length_uses_offered_at_id_idx;
CREATE INDEX ON texts (style, length, uses, offered_at NULLS FIRST, id);
