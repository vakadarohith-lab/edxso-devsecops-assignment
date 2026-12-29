# Blameless incident postmortem (fictional scenario)

**Status:** tabletop analysis based only on the assignment scenario. No real customer incident occurred in this demo.  
**Severity:** SEV-1 (generation unavailable while credits are deducted).  
**Customer impact:** 312 failed generations; credits remained deducted at rollback. Exact affected users and credit amounts require reconciliation from the job and billing ledger.

This is a fictional exercise using the incident facts in the assignment. The number of unique affected customers, the number of credits per failed request, and any downstream support costs are unknown. We would not publish an invented refund total or claim that the rollback itself restored balances.

## Summary and root cause

A manually deployed frontend release on Friday referenced `http://localhost:8000/api`. In a customer's browser, localhost points to the customer's own device, not the production API. Sign-ups continued, but every generation attempt failed. The synchronous workflow charged credits before successful completion, so users lost credits despite receiving no output.

The triggering cause was an environment-specific API base URL shipped in the production frontend. The broader causes were a manual release without a production-like smoke test, no staged rollout or automated rollback, and credit accounting that was not coupled to successful job completion. This is a system and control failure, not an individual failure.

The immediate symptom was confined to generation because browser requests went to each customer's own loopback address. Sign-ups could remain healthy if they used a different route or origin. This split behavior is why a general homepage or sign-up check would have given false confidence. The credit deduction is a separate correctness failure: the system recorded a charge before it could prove that generation had completed. Both conditions had to be addressed; reverting the frontend only stopped new failed requests.

## Timeline (IST)

| Time | Event |
|---|---|
| 10:05 | New frontend version deployed manually on Friday morning. |
| 10:20 | Sign-ups continue; Generate Video fails; credits are deducted. |
| 12:40 | First customer complaint arrives via WhatsApp. |
| 13:30 | Developer finds production frontend calling `http://localhost:8000/api`. |
| 14:10 | Old version manually restored. 312 generations failed; credit refunds remain outstanding. |

## Detection gap

Monitoring did not detect the failed user journey promptly. The team learned of it from a customer complaint, 2 hours 20 minutes after failures began. A basic frontend availability check would not have caught this because the page loaded and sign-ups worked. The system needed a synthetic generation smoke test, API error/job-failure alerts and a signal that compared failed jobs with charged credits.

During a real investigation we would preserve the deployed frontend artifact and its API configuration, release timestamp, browser network trace from a test account, API and edge logs, job records, and credit transactions. The question is whether all 312 attempts reached the server, failed in the browser before submission, or were charged through another path. That distinction determines the reconciliation query and the customer message. The exercise timeline does not establish it, so the postmortem keeps that uncertainty explicit.

## Corrective actions

| Priority | Owner | Action | Verification |
|---|---|---|---|
| P0 | Frontend | Build API origins from environment-specific configuration; fail CI when production bundle contains localhost origins. | Inspect built artifact and run staging smoke test. |
| P0 | Platform | Run an automated post-deploy synthetic generation and poll the job to terminal state. | Block rollout if create/poll flow fails. |
| P0 | API/Product | Reserve credits, consume only on success and reconcile failed/abandoned jobs idempotently. | Verify ledger and retry scenarios with synthetic users. |
| P1 | SRE | Alert on 5xx/job failure rate and credit/job mismatches within five minutes. | Trigger a controlled failure in the demo and capture alert. |
| P1 | Release owner | Use canary/staged rollout with health gates and automated rollback. | Exercise rollback in staging. |
| P1 | Support/Product | Produce affected-user list from generation IDs and send a verified credit-restoration notice. | Reconcile all 312 IDs; record refund status and exceptions. |

## Affected-user and credit reconciliation

Freeze further charge attempts, then query the authoritative generation and credit-ledger records for the 10:20–14:10 IST window. Identify each failed generation by job/request ID, account, charge and output state. Deduplicate retries and exclude successful jobs. Reverse each unmatched charge exactly once using an idempotent adjustment keyed to the original charge. Reconcile totals (312 failed jobs versus restored charges), separately review ambiguous records, and have a second operator approve the final totals. Notify affected users only after the list and balance changes are verified.

The recovery operator should first produce a read-only candidate list and a summary by account and charge amount. A second operator reviews a sample against raw logs and confirms the time window and exclusion rules. Apply adjustments in small batches with a durable record of the original charge ID, adjustment ID, timestamp, and operator. Re-run the query after each batch; any duplicate, missing charge, or successful output goes to a manual exception queue rather than an automatic refund. Close the incident only when every failed generation is classified as restored, already refunded, not charged, or unresolved with a named owner.

## Prevention and learning

The API smoke test, production bundle check, staged rollout, job-failure alert and credit reconciliation alert would each have shortened or prevented impact. The team should rehearse rollback and refunds and ensure deployment ownership is clear. Remaining unknowns include the exact number of affected accounts and amount of credit until the ledger is queried.

The release owner should require a staging browser test from outside the application host and a post-deploy test that creates a synthetic job and polls it to success. A failed test blocks promotion or triggers rollback while the rollout is still small. The API and product teams should prove that a failed or abandoned job leaves no consumed credit, including retries and lost queue acknowledgements. SRE should drill the alert path to an on-call receiver, not merely observe an alert in Prometheus. Support should use an approved, factual notice after the reconciliation list is signed off. Each corrective action needs a due date and a later verification record; the table above names the owner and the acceptance check but does not claim these production changes are already deployed.
