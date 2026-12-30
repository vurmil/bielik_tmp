-- S009: rola „backend” nie zmienia ani nie usuwa wysłanych próbek i nie widzi kont panelu.
DO $$ BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'backend') THEN
        CREATE ROLE backend LOGIN;
    END IF;
END $$;
GRANT SELECT, INSERT ON consents, texts, writers, samples TO backend;
GRANT UPDATE (uses, offered_at) ON texts TO backend;
GRANT SELECT, INSERT, UPDATE, DELETE ON drafts TO backend;
