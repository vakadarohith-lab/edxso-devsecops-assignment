# Phase 6 security assessment and local retest (29 December 2026, IST)

## Scope and method

Only this locally owned Compose demo, its static frontend, source files, and fictional accounts were assessed. No EDXSO production service, third-party site, or real account was tested. The browser-visible surface is `/`, `/api/client-config`, `/api/account`, `/api/generate`, `/api/jobs/{id}`, `/api/jobs/{id}/retry`, `/health`, and `/metrics`. Redis and Postgres are private Compose services. Grafana and Prometheus are available on host loopback for local operators. There is no file storage, Supabase, external identity provider, payment service, or third-party generation API in this demo.

The static HTML/JavaScript and its requests were inspected for embedded credentials, prompts, internal hosts, and business rules. The frontend contains a public `/api` base, demo request headers, and a fictional prompt; generation and credit logic remain server-side. The earlier secret scan, dependency audit, image scan, and bundle-context review are recorded in [Phase 4](phase4-security-evidence.md). Public configuration is not itself a secret.

## Observed results

| Check | Local evidence | Interpretation |
|---|---|---|
| Cross-user job read | A different fictional `X-User-ID` received HTTP 404 for a completed Phase 6 job. | Owner-scoped query works for this route, but the caller can choose any demo identity. |
| Restricted database role | Before: runtime connected as `studio`, a Postgres superuser with create-database and create-role powers. After: `studio_app` has none of those powers, has SELECT/INSERT/UPDATE on `accounts` and `jobs`, and has no DELETE grant. | Least-privilege improvement for direct DB access. Row Level Security remains off; API authorization is still the isolation layer. |
| Post-change job flow | A fictional job succeeded through the edge and restricted DB role; its user ended with 9 available and 0 reserved credits. A different user received 404. | Basic generation and credit flow still works after the role change. |
| Controlled high-rate read | 50 concurrent GETs to the public `/api/client-config` endpoint through local Nginx returned 21 HTTP 200 and 29 HTTP 429. | The local IP rate limit mitigated this bounded burst; it is not a bot challenge or a full WAF. No private records were extracted. |
| Missing identity header | Twelve spaced GETs to `/api/account` returned twelve HTTP 401 responses. | API rejected absent demo identity; this does not prevent caller-chosen identity spoofing. |
| Security alert configuration | Prometheus loaded `RepeatedAuthorizationFailures` and `AbnormalAPIRequestVolume` rules with `health=ok`. After the synthetic 401 requests, `RepeatedAuthorizationFailures` was observed firing at about 11:34 IST. | The unauthorized-response alert worked locally. The API-volume rule was loaded but was not driven to firing; notification delivery is not configured. |
| Caller-chosen identity retest | A direct local `GET /api/account` with `X-User-ID: phase6-restricted-db` returned that fictional account and its nine available credits. | F-01 is reproducible. The header must be replaced by verified, server-derived identity before any public deployment. |
| Clean database bootstrap | An isolated second Compose project initialized a fresh Postgres volume with the restricted `studio_app` role; five simultaneous requests with the same idempotency key returned the same job ID, reserved one credit, and completed with nine available and zero reserved credits. | Fresh setup and concurrent duplicate handling work locally. The isolated project and volumes were removed after the check. |

The edge currently permits 10 requests/s per client IP across `/api/` with burst 20; generation submissions have a stricter 5 requests/s limit with burst 10. Limits are per apparent source IP, so NAT sharing can affect legitimate users and distributed low-rate clients can evade them. Nginx does not inspect application intent. Real authentication, server-side authorization, bot controls, a production WAF, and tuning from traffic data remain necessary for deployment beyond localhost.

The database has two application tables, `accounts` and `jobs`; neither has RLS enabled. This demo does not use Supabase. The new restricted role limits table operations but can still read all rows if its credential is compromised. A production design should combine a separate admin identity, stronger credential management, a credit ledger, and row-level or service-level isolation appropriate to its trust model.

After local Git initialization, Gitleaks 8.30.1 scanned the committed history and reported no leaks. The ignored runtime `.env` was not tracked. The published tree also excludes `.env`, and hosted security run 2 passed its Gitleaks step.

The deeper image audit found 77 fixed high and 3 fixed critical findings in the old Nginx 1.27 Alpine image. The edge now builds from a supported official Nginx Alpine 3.24 digest and upgrades Alpine packages during build. The rebuilt edge image had zero fixed high/critical findings in Trivy's 29 December 2026 database; the rebuilt API image also had zero under the same filter. This filter excludes lower-severity and unfixed issues. Package upgrades at build time can change over time, so the exact built image digest and CI scan should be recorded for each release.

The API's metrics originally labeled every `/api/jobs/{uuid}` request with its literal UUID. A later request showed the bounded label `route="/api/jobs/{id}"` after normalization. This controls Prometheus series growth; it does not change the external route or job authorization.

The final local dependency and source checks ran in a clean Python 3.12 container: `pip-audit -r requirements.txt` reported no known vulnerabilities, and `bandit -r app -ll -q` exited successfully. These results are scoped to the pinned requirements and checked Python code.

## Release criteria

The local source checks in [Phase 4](phase4-security-evidence.md) passed at their stated scope. The GitHub workflow is configured to fail on a dependency audit failure, medium/high Bandit finding, fixed high/critical image vulnerability, or Gitleaks finding. Its first hosted run failed during action setup due to an invalid Trivy Action tag; after the tag fix, the [second run](https://github.com/vakadarohith-lab/edxso-devsecops-assignment/actions/runs/52483262736) passed every configured check. Any new finding should be reviewed before release; absence of a finding is not a guarantee of safety. Public deployment is blocked by the intentional `X-User-ID` identity shim, missing external auth, and untested external browser path. This repository is a local assessment prototype.
