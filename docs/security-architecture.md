# Security architecture and trust boundaries

```mermaid
flowchart TB
  U[Untrusted browser / automation] -->|HTTPS in a real deployment; demo is local HTTP| E[Local Nginx IP rate limit; production WAF needed]
  E --> A[API: input validation + owner-scoped job query]
  A --> Q[(Private Redis queue)]
  A --> D[(Postgres: account + job state)]
  W[Worker container] --> Q
  W --> D
  CI[GitHub Actions scanners] -->|dependency + code + secret findings| R[Release decision]
  A --> M[Prometheus metrics]
  M --> G[Grafana dashboard / alerts]
```

| Asset | Threat | Control in this demo | Evidence to capture |
|---|---|---|---|
| Job records | IDOR / cross-user read | Query scopes by both job ID and demo user ID | Same job requested as a different user returns 404 |
| Credits | Retry double-charge / failure charge | Idempotency key and transactional reservation; release on worker failure | Repeated key returns same job; before/after account balance |
| API capacity | Automated high-rate submission or scraping | Local Nginx IP rate limit, queue-depth and volume alerts; production WAF remains proposed | Bounded 50-request scrape: 29 HTTP 429 responses; k6 load report |
| Source and dependencies | Secret/dependency exposure | Gitleaks, pip-audit, Bandit and Trivy checks | Local scan results; first hosted workflow run pending |
| Proprietary prompts / logic | Bundle or network disclosure | Keep generation logic in worker/API; do not put secrets in frontend | Static frontend and public config review in Phase 6 report |

## Visual risk assessment

```mermaid
flowchart LR
  A[Job records and credits] --> T1[Identity spoofing: HIGH]
  T1 --> C1[Local-only binding; owner-scoped queries]
  C1 --> E1[Cross-user 404; real auth pending]
  B[API capacity] --> T2[High-rate automation: MEDIUM]
  T2 --> C2[Nginx IP limits; Prometheus alert]
  C2 --> E2[50 GETs: 21 accepted, 29 limited]
  D[Database] --> T3[Privileged credential: HIGH before fix]
  T3 --> C3[Restricted studio_app role]
  C3 --> E3[No superuser/create powers; job retest passed]
  F[Code and secrets] --> T4[Image or bundle disclosure: MEDIUM]
  T4 --> C4[Build exclusion and CI scans]
  C4 --> E4[Local Gitleaks, Trivy, pip-audit results]
```

The local demo binds published ports to `127.0.0.1`, and `.dockerignore` excludes `.env` from the image build context. It has a local Nginx rate limit but no managed WAF, bot challenge, or production authentication. WAF challenges cannot replace server-side authorization and do not stop low-rate abuse by an authenticated account. See [Phase 6 security test report](phase6-security-test-report.md) for measured checks and residual risks. Never probe third-party systems as part of this exercise.
