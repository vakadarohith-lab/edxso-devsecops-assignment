# Phase 4 local security review (29 December 2026, IST)

Scope: this repository, its locally built images, and fictional requests to `127.0.0.1`. No EDXSO systems or real user data were probed.

## Findings and changes

| Check | Before | Change / observed retest |
|---|---|---|
| Published ports | Compose published API, Prometheus and Grafana on all host interfaces (`0.0.0.0`). | All three now publish on `127.0.0.1` only, confirmed by `docker compose ps`. Redis and Postgres have no host-published ports. |
| Build context | The ignored local `.env` was still available to Docker's build context. | Added `.dockerignore`; `docker compose build api worker` completed, and the transferred app build context was 508 bytes after the dependency edit. Runtime `.env` remains separate from the image. |
| Dependency audit | `pip-audit -r requirements.txt` found 14 Starlette 0.41.3 advisory entries (including repeated IDs) through FastAPI 0.115.6. | Pinned FastAPI 0.170.1 and Starlette 1.11.2. The same audit then reported `No known vulnerabilities found` on 29 December 2026. This is a snapshot of the advisory database, not a guarantee of future safety. |
| Python code scan | CI had a Bandit step but no local run evidence. | `bandit -r app -ll` scanned 247 lines and reported zero medium or high issues, with no skipped lines. |
| Source pattern review | No local secret scan result. | A high confidence pattern search excluding `.env` found zero files matching AWS access key, private key block, or GitHub classic token patterns. This is narrower than a full Gitleaks scan. |
| Image vulnerability scan | Docker Scout required a Docker ID login. | Exported the rebuilt API image and scanned it with Trivy 0.77.0. With `HIGH,CRITICAL` severity and `--ignore-unfixed`, it reported zero vulnerabilities in Debian 13.8 and Python packages. Lower severities and unfixed issues were outside this filtered check. |
| Shareable-file secret scan | CI had a Gitleaks step but no local result. | Staged the files intended for sharing, excluding the ignored runtime `.env`, and ran Gitleaks 8.30.1 in directory mode. The final rescan covered about 54 KB and reported `no leaks found`. |
| Identity boundary | `X-User-ID` is supplied by the caller. | A request with no header returned 401; a caller-selected synthetic ID returned 200. This remains an intentional demo limitation, so the stack must remain local. |
| Post-upgrade job flow | Framework upgrade could affect request handling. | A new synthetic job moved `queued` to `succeeded`; available credits changed 10 to 9, reserved credits ended at 0, and a different synthetic user received 404 for the job. |

## Remaining release checks

The GitHub Actions workflow includes pip-audit, Bandit, Trivy image scanning and Gitleaks. The first hosted run failed during action setup because of an invalid Trivy Action tag; the corrected second run passed. Local Trivy and Gitleaks scans passed with the scopes stated above. A Docker Scout scan was also attempted, but that separate tool required a Docker ID login. Review later advisory changes before accepting a release.

Real authentication, a rate limit or WAF, and external browser smoke checks remain necessary before any internet-facing deployment. The demo's `X-User-ID` header can impersonate an account; localhost binding only reduces reachability on this machine.
