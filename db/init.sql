CREATE TABLE IF NOT EXISTS accounts (
  user_id text PRIMARY KEY,
  available_credits integer NOT NULL DEFAULT 10 CHECK (available_credits >= 0),
  reserved_credits integer NOT NULL DEFAULT 0 CHECK (reserved_credits >= 0)
);
CREATE TABLE IF NOT EXISTS jobs (
  id uuid PRIMARY KEY,
  user_id text NOT NULL REFERENCES accounts(user_id),
  idempotency_key text NOT NULL,
  status text NOT NULL CHECK (status IN ('queued','running','succeeded','failed')),
  simulate_failure boolean NOT NULL DEFAULT false,
  error_code text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(user_id, idempotency_key)
);
CREATE INDEX IF NOT EXISTS jobs_user_created ON jobs(user_id, created_at DESC);
