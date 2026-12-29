# Assignment 1 final local audit — 29 December 2026 (IST)

## Verdict

The assignment package is published at `https://github.com/vakadarohith-lab/edxso-devsecops-assignment`, and its second hosted security CI run passed. The first run failed during setup because the Trivy Action tag was invalid; the workflow was corrected to `v0.36.0`. The whole hand-in is **not yet completed**: candidate review and Google Form submission remain outstanding. This prototype must stay on localhost because demo identity is caller chosen. “Passed” below means the stated check passed; it does not mean production readiness.

| Assignment area | Status | Evidence and remaining limit |
|---|---|---|
| 1. Reliable async generation and credits | Local demo passed | Separate API/Redis/RQ worker/Postgres; reservation, success, failure release, retry, idempotency, and owner-scoped lookup are documented in `phase2-evidence.md`. A fresh isolated Compose database booted with the restricted role. Five simultaneous requests using one idempotency key returned one job ID and one reservation; the completed fictional account had nine available and zero reserved credits. A scheduled reconciler and append-only ledger remain production work. |
| 2. Infrastructure and deployment | Local demo passed; public deployment blocked | Compose services start, health checks pass, and the edge, Prometheus and Grafana publish only on `127.0.0.1`. Nginx syntax passed. `X-User-ID` is not authentication, so this must not be exposed as a public application. |
| 3. Monitoring and incident detection | Local evidence passed; paging incomplete | Grafana screenshot shows live request, latency, queue, worker and frontend panels. The `FrontendPointsToLocalhost` rule was observed firing in about two minutes, within the requested five-minute target. Two security rules are loaded; `RepeatedAuthorizationFailures` fired after synthetic 401s. The volume rule did not fire in a drill. Notification routing is not configured. See `phase3-evidence.md` and `phase6-security-test-report.md`. |
| 4. 50-user load comparison | Passed for tested local scope | One versus five workers: all 100 submissions were accepted and all 100 jobs succeeded. Batch completion fell from 61.77 to 15.62 seconds, while submission p95 rose from 0.94 to 2.29 seconds. The run was a single 50-user burst per configuration against the internal API, before the later edge and metrics changes. See `phase5-load-test-evidence.md` and raw k6 output. |
| 5. Incident postmortem | Prepared | The fictional localhost incident has a two-page A4 PDF, Markdown source, timeline, impact limits, cause, detection, recovery, and follow-up actions. The rendered pages were visually checked. |
| 6. Product-security assessment | Prepared with open high risks | Attack surface, frontend/network review, bounded scraping test, trust-boundary diagrams, and 13-finding register are present. Rate limiting and a restricted Postgres role were retested. F-01 caller-chosen identity and F-11 missing database row isolation remain open. A managed WAF, bot challenge, and real account system are not implemented. See `findings.md` and `phase6-security-test-report.md`. |
| 7. Scanning and security operations | Local and hosted checks passed | A clean Python 3.12 container ran `pip-audit -r requirements.txt` with no known vulnerabilities and `bandit -r app -ll -q` successfully. Trivy 0.77.0 with its 29 December database reported zero fixed high/critical findings in the rebuilt API and patched Nginx edge images; this filter excludes lower-severity and unfixed issues. [Hosted security run 2](https://github.com/vakadarohith-lab/edxso-devsecops-assignment/actions/runs/52483262736) passed the dependency, Bandit, both image, and Gitleaks steps. A runbook and two security alert rules are present. |
| Visuals and hand-in | Package published; form pending | Architecture/security diagrams use editable Mermaid. Dashboard and firing-alert PNGs were visually inspected. The Google Form now lists “DevOps Engineer Intern”; it also requests the public assignment link and personal fields. No form response has been sent at this audit update. |

## Last local checks

- `docker compose config --quiet`, `docker compose exec -T edge nginx -t`, and `GET /health` passed after the edge and API rebuilds. API, database, Redis, edge, worker, Prometheus and Grafana were running; API, database and Redis reported healthy.
- A synthetic job-ID request produced `route="/api/jobs/{id}"` in `/metrics`, confirming the metrics-label fix.
- A direct local request with `X-User-ID: phase6-restricted-db` returned that fictional account's nine available credits. This reproduces F-01 and is the main public-deployment blocker.
- The old Nginx image had 77 fixed high and 3 fixed critical Trivy findings. The rebuilt edge had zero at the stated filter. These are time-specific scanner results, not a guarantee of no vulnerabilities.
- Gitleaks 8.30.1 scanned the local committed history after the main audit changes and found no leaks. The local `.env` remains ignored. The PDF is explicitly marked binary in `.gitattributes` and its committed blob length matches the working file (7,950 bytes).

## Remaining hand-in sequence

1. The candidate reviews the source and evidence, reruns key checks personally, and updates `ai-use-disclosure.md` only with verification actually performed.
2. Enter the candidate's own name, application email, phone and hybrid-work answer. Select the now-visible “DevOps Engineer Intern” role, submit the public repository URL through the form, and retain the confirmation.

The assignment email's 72-hour window from about 01:01 IST on 29 December places the stated deadline at about **01:01 IST on 1 January 2027**. Confirm against the original email if the organization provides a different cutoff.
