# Security checks and release decisions

The GitHub Actions workflow runs on pushes and pull requests. It installs `pip-audit` and Bandit, audits pinned Python requirements, scans Python source at medium/high severity, builds both API and edge images, scans fixed high/critical vulnerabilities in both with Trivy, and runs Gitleaks. Each step returns a failing status when its configured check fails; no deployment job is included. Hosted run 1 failed during action setup because `aquasecurity/trivy-action@0.28.0` was unavailable. The tag was corrected to `v0.36.0`; [run 2](https://github.com/vakadarohith-lab/edxso-devsecops-assignment/actions/runs/52483262736) passed all checks.

| Result | Decision for this local assessment |
|---|---|
| Secret finding in committed files | Block sharing until the secret is removed from history and rotated if it was real. |
| Known vulnerable dependency, medium/high Bandit finding, or fixed high/critical image finding | Block release; review the finding and retest after a fix or document an explicit owner-approved exception. |
| Lower-severity or unfixed image issue, scanner database change, or untested production control | Record as warning with owner and review date; do not claim the absence of risk. |
| Failed post-deploy browser generation flow, missing real authentication, or exposed demo services | Block any public deployment even when code scanners pass. |

The workflow does not currently enforce branch protection, signed builds, a staging smoke test, or deployment approval. These are release-process gaps, not passed checks.
