# Phase 2 local verification (29 December 2026, IST)

Environment: Docker Desktop 29.7.2 on Windows; Compose services `api`, `worker`, `db`, `redis`, `prometheus`, `grafana`. These checks used fictional local users and default 30-second generation delay. They are functional checks, not a load test or production performance claim.

| Scenario | Observed result | Credit state |
|---|---|---|
| Normal job for `phase2-alice` | `queued` → `running` → `succeeded`; same job ID throughout | Available 10 → 9, reserved 0 → 1 → 0 |
| Repeated `Idempotency-Key` for `phase2-bob` | Returned the existing job ID with `idempotent_replay: true` | One reservation only: available 9, reserved 1 |
| Cross-user read | Different synthetic user requested Bob's job and received HTTP 404 | No account change |
| Controlled worker failure for `phase2-bob` | `failed` with `GENERATION_FAILED` | Available 9 → 10, reserved 1 → 0 |
| Explicit retry of Bob's failed job | `queued` → `succeeded` using the same API job ID | Available 10 → 9, reserved 0 → 1 → 0 |
| Abandoned queued job for `phase2-abandoned` | Worker stopped; job timestamp deliberately aged by 20 minutes; `python -m app.reconcile` marked it `failed` with `ABANDONED_JOB`; worker restarted and skipped the failed job | Available 9 → 10, reserved 1 → 0 |
| Invalid job ID | HTTP 422 | No account change |

After the checks, `/health` returned `{"status":"ok","worker_queue":"generation"}` and all six Compose services were running. The API, database and Redis had healthy status.

## Limits of this evidence

- A repeated idempotency request was checked sequentially. The API also takes a database advisory transaction lock on the `(user, idempotency_key)` pair to serialize concurrent duplicates, but a parallel stress check has not yet been recorded.
- Queue enqueue failure is handled by releasing the reservation and returning HTTP 503. That failure was not induced in this check.
- The abandoned-job test intentionally changed one synthetic row's timestamp; it is evidence of the reconciliation path, not an observed real crash.
- No 50-user load-test result is claimed here. That belongs in Phase 5.
