# EDXSO DevSecOps & Product Security Assignment 1

Small local demonstration of reliable asynchronous generation, safe demo-credit reservation, monitoring and security checks. All identities and generated content are fictional. This is an assignment prototype, not a production authentication or billing system.

## Run locally

Requirements: Docker Compose v2. Copy `.env.example` to `.env`, change all three local-only password placeholders, and make the password in `DATABASE_URL` match `APP_DB_PASSWORD`, then run:

```sh
docker compose up --build -d
docker compose ps
```

Demo web page: `http://localhost:8000/`  
API health: `http://localhost:8000/health`  
Metrics: `http://localhost:8000/metrics`  
Prometheus: `http://localhost:9090`  
Grafana: `http://localhost:3000` (`admin` with `GRAFANA_ADMIN_PASSWORD` from your local `.env`).

The demo identity header is `X-User-ID`; it is intentionally a local testing shim and **must not be used as authentication in a public deployment**. Create a job:

```sh
curl -i -X POST http://localhost:8000/api/generate \
  -H 'Content-Type: application/json' -H 'X-User-ID: alice' -H 'Idempotency-Key: demo-request-0001' \
  -d '{"prompt":"fictional product video"}'
```

Poll the returned job URL with the same `X-User-ID`. Another user should receive 404. One demo credit is reserved when the job is accepted, consumed on success, and returned on worker failure. Reusing the same idempotency key returns the existing job. Failed jobs may be retried with `POST /api/jobs/{id}/retry` if the user has another available credit.

To demonstrate failure handling locally, add `"simulate_failure": true` to the JSON body. The worker marks the job failed and releases its reservation after the configured generation delay. `POST /api/jobs/{id}/retry` clears this synthetic failure flag for the retry.

For an existing local database created before the Phase 2 update, apply the additive `db/migrate-002.sql` migration (`Get-Content db/migrate-002.sql | docker compose exec -T db psql -U studio -d studio` in PowerShell). The running local demo has already received this migration. Existing databases must also run `docker compose exec -T db sh /docker-entrypoint-initdb.d/002-app-role.sh` once after adding `APP_DB_PASSWORD`; new databases run it automatically during initialization. The runtime API and worker connect as restricted `studio_app`, while the `studio` superuser is reserved for database administration.

If a worker crashes or an enqueue acknowledgement is lost, run `docker compose run --rm api python -m app.reconcile`. It marks queued/running jobs older than 15 minutes as failed and releases each reservation once. Set `STALE_JOB_MINUTES` if the expected queue wait is longer; the minimum accepted threshold is five minutes. Schedule this command in a real deployment and audit its output. A late worker will see the failed status and skip the generation result.

## Repo map

- `app/`: API and separate worker
- `edge/`: local Nginx API rate limits
- `db/init.sql`: minimal schema and constraints
- `monitoring/`: Prometheus alerts and provisioned Grafana dashboard
- `load-test/`: k6 script that submits one job concurrently for each of 50 virtual users
- `docs/`: architecture/trust boundaries, findings, incident postmortem, runbook and measured load-test report
- `docs/phase2-evidence.md`: observed local job, retry and credit outcomes
- `docs/phase3-evidence.md`: live monitoring and localhost incident drill outcomes
- `docs/phase4-security-evidence.md`: local security review, dependency fix and residual risks
- `docs/phase5-load-test-evidence.md`: one-worker and five-worker load test results, limitations and raw-output links
- `docs/phase6-security-test-report.md`: attack surface, controlled scraping result, database role retest and release criteria
- `docs/ai-use-disclosure.md`: AI assistance and candidate verification disclosure
- `docs/ci-release-policy.md`: blocking versus warning scan results and deployment gaps
- `docs/submission-checklist.md`: final review, publication and form requirements
- `docs/final-audit.md`: requirement-by-requirement completion status and remaining hand-in work
- `docs/postmortem.pdf`: two-page, rendered version of the fictional incident postmortem
- `.github/workflows/security.yml`: dependency, code and secret scanning

## Assignment evidence still to capture

The load-test output is recorded in `docs/phase5-load-test-evidence.md` and `load-test/results/`. The live Grafana dashboard and a firing localhost alert are captured in `screenshots/` and described in `docs/phase3-evidence.md`; local security checks and retests are in `docs/phase4-security-evidence.md` and `docs/phase6-security-test-report.md`. The first hosted CI run failed at action setup; the corrected [second run](https://github.com/vakadarohith-lab/edxso-devsecops-assignment/actions/runs/52483262736) passed. See `docs/submission-checklist.md` for the remaining handoff. Do not include credentials or real personal data in the public repository.

## Known limitations

The `X-User-ID` demo header is not real authentication. The prototype uses account counters and job state rather than a full append-only credit ledger. Stale-job reconciliation is a manual command in this demo and should be scheduled with audit logging in production. Prometheus alert rules are provisioned, but notification delivery needs an alert receiver. The database runtime role is restricted, but RLS is off and app credentials can read both tables. Dependency/image scan results must be reviewed before claims are made.

Compose publishes the Nginx edge, Prometheus, and Grafana only on `127.0.0.1`; the API is private to Compose. Do not expose this demo to the internet or a shared network: anyone who can call the API can choose an `X-User-ID` and access that demo identity's account or jobs. `.dockerignore` excludes the local `.env` from the Docker build context.
