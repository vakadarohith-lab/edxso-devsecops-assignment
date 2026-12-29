# Local operations and incident runbook

## Start / stop / rollback

1. Copy `.env.example` to `.env`; replace both local password placeholders.
2. Ensure `DATABASE_URL` uses `studio_app` and the same password as `APP_DB_PASSWORD`. Run `docker compose up --build -d`; check `http://localhost:8000/health` through the local Nginx edge.
3. Grafana is at `http://localhost:3000` (`admin` / `GRAFANA_ADMIN_PASSWORD` from the ignored `.env`); Prometheus is at `http://localhost:9090`.
4. Roll back by checking out the last known-good commit and running `docker compose up --build -d`. Preserve the database volume and inspect queued jobs before retrying.

For a pre-existing database, apply the additive `db/migrate-002.sql` if needed and run `docker compose exec -T db sh /docker-entrypoint-initdb.d/002-app-role.sh` before restarting API and worker with the `studio_app` connection. New databases run the role script during initialization. Never put the local `.env` into version control.

The edge limits `/api/` to 10 requests/s per apparent client IP with burst 20, and `/api/generate` to 5 requests/s with burst 10. A 429 spike can be legitimate shared-IP traffic or abuse; inspect route, source and user impact before tuning. Nginx access/error logs show edge rejections; API metrics do not include requests rejected before reaching FastAPI. The Prometheus security rules watch repeated 401/403 responses and high API volume observed by FastAPI. Notification delivery needs an Alertmanager or Grafana contact point in a real deployment.

## FrontendPointsToLocalhost response

1. Check `http://localhost:8000/api/client-config` and the `frontend_config_valid` metric. A value of `0` means the served API base uses a loopback host that remote browsers cannot reach.
2. Set `FRONTEND_API_BASE` to the deployment's reachable API origin or `/api` for this same-origin demo. Recreate the API service and verify `/api/client-config` returns the intended value.
3. Confirm `frontend_config_valid` returns to `1` and the Prometheus alert becomes inactive. Verify a Generate request from a browser outside the server in a real deployment.

## Triage, contain, preserve, remediate, recover, communicate

- **Triage:** check API/worker health, 5xx rate, queue depth, job states, deploy timestamp and request/job IDs.
- **Contain:** pause new generation requests or stop the worker if it is corrupting state; do not delete the queue or database.
- **Preserve:** export relevant structured logs, job IDs, timestamps and deployment metadata; restrict access to the incident record.
- **Remediate:** revert the bad release, fix configuration, and verify the frontend API base URL in a staging smoke check.
- **Recover:** reconcile each failed job against the credit reservation and generation record; release/refund exactly once; resume workers gradually.
- **Communicate:** notify affected users with verified impact and resolution; record owner, timeline and follow-up actions.

## Fictional incident: corrective actions

| Priority | Owner | Action |
|---|---|---|
| P0 | Frontend | Block production builds that contain localhost API origins; require environment-specific config. |
| P0 | Platform | Add post-deploy smoke test that creates a synthetic job and verifies status progression. |
| P0 | Product/API | Make credit reservation idempotent and reconcile failed/abandoned jobs from a ledger. |
| P1 | SRE | Alert on elevated generation failures and credit/job mismatch within five minutes. |
| P1 | Release owner | Use staged rollout and automated rollback on health-check failure. |
| P1 | Support | Build a job-to-user impact query and a customer communication template. |

Never test against EDXSO production. Use only this local demo and synthetic data.
