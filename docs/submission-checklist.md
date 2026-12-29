# Submission handoff

The assignment email arrived at 01:01 IST on 29 December 2026 and gives 72 hours, so the stated deadline is about 01:01 IST on 1 January 2027. Submit through the linked Google Form using the application email address. The assignment asks for a public GitHub repository and visual evidence; submitted links should allow anyone with the link to view.

## Prepared locally

- The [public repository](https://github.com/vakadarohith-lab/edxso-devsecops-assignment) has application, worker, Redis/Postgres, Nginx edge, Compose configuration, CI workflow, scripts, evidence, diagrams in editable Mermaid source, monitoring screenshots, postmortem and runbook.
- Phase 5 includes raw k6 output and measured before/after results.
- Phase 6 records the local security checks and residual risks. The ignored `.env` is not in Git. See `docs/final-audit.md` for the final committed-history secret scan and requirement-by-requirement status.
- AI assistance is disclosed in `docs/ai-use-disclosure.md`. The candidate should review and independently verify the material before representing it as their work.

## Before submitting

1. Review the architecture and security diagrams, dashboard and alert screenshots, postmortem, test reports and limits. Run the local demo or spot checks personally and update the AI disclosure only with what you independently verified.
2. The first hosted CI run failed at setup because the Trivy Action tag could not be resolved. The corrected [second run](https://github.com/vakadarohith-lab/edxso-devsecops-assignment/actions/runs/52483262736) passed. The published tree contains no `.env`.
3. Open the [submission form](https://docs.google.com/forms/d/e/1FAIpQLSdsOvyUA-eBUiv5trK0pz8o2UhKhfSWeKoUKBQDd7cILAiKUA/viewform) with the application account. It asks for name, email, contact number, role, a public assignment link, and whether a hybrid role at Nehru Enclave is acceptable. The role dropdown now includes “DevOps Engineer Intern.”
4. Use the candidate's own details and truthful hybrid preference, submit the public repository URL, and retain the confirmation.

The repository is public. No form response or HR email had been sent at this checklist update; the HR clarification is saved as a draft at the candidate's request.
