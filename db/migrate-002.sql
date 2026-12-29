ALTER TABLE jobs ADD COLUMN IF NOT EXISTS simulate_failure boolean NOT NULL DEFAULT false;
