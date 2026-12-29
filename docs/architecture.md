# Architecture and trust boundaries

```mermaid
flowchart LR
  Browser[Demo client] -->|HTTP; local only| Edge[Nginx IP rate limits]
  Edge -->|demo identity header| API[FastAPI]
  API -->|enqueue job| Redis[(Redis queue)]
  Worker[Isolated RQ worker] -->|claim / update| DB[(Postgres)]
  API --> DB
  Worker -->|consume| Redis
  Prom[Prometheus] -->|scrape /metrics| API
  Grafana[Grafana dashboard] --> Prom
  CI[GitHub Actions: dependency, secret, code scans] -. gates changes .-> API
```

## Trust boundaries and assumptions

- The browser and request headers are untrusted. `X-User-ID` is a **demo-only identity shim**, not authentication. A production version must validate signed sessions or tokens at the API and derive the user ID from that trusted identity.
- The API validates input, owns authorization checks, and writes state. The worker runs separately and accesses only the queue and database it needs.
- Redis, Postgres and the API are private Compose services; the Nginx edge, Prometheus UI and Grafana UI are published on host loopback only.
- The runtime API and worker use restricted Postgres role `studio_app`; the database administrator role is separate. RLS is not enabled, and the API's owner-scoped queries still matter.
- The database reserves one credit transactionally before enqueue. Success consumes the reservation; enqueue/worker failure returns it. A manual stale-job reconciler handles process death between database commit and queue acknowledgement; a real deployment should schedule and audit it.
- Secrets come from environment variables in local development. This repository contains placeholders only.
