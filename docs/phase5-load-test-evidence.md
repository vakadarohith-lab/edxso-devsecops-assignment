# Phase 5 load test (29 December 2026, IST)

## Setup and method

The local Docker Compose stack ran on Windows 10 (build 19045), an Intel Core i3-8130U (4 logical CPUs), and 7.9 GiB RAM. Docker Engine was 29.7.2, Compose 5.5.1, and the official `grafana/k6:latest` image reported k6 2.4.0. The stack contained API, Postgres, Redis, Prometheus, Grafana, and workers. No external service or real user account was involved.

The [k6 script](../load-test/generate.js) submitted one synthetic generation request for each of 50 virtual users. Each run used distinct fictional user IDs and idempotency keys. Both runs used `GENERATION_SECONDS=1`; the baseline had one worker, and the comparison had five. The API and database remained on the same host. The k6 container joined the Compose network and targeted `http://api:8000`, avoiding host loopback routing. The submission test ended when all requests returned; database job outcomes and batch completion were checked separately afterward. There is no Git commit identifier for this local deliverable.

## Results

| Measure | One worker | Five workers |
|---|---:|---:|
| Accepted submissions (HTTP 202) | 50/50 | 50/50 |
| k6 HTTP failures | 0/50 | 0/50 |
| Submission rate during burst | 51.09 requests/s | 21.39 requests/s |
| Submission HTTP p95 | 0.942 s | 2.286 s |
| Final job outcomes | 50 succeeded, 0 failed | 50 succeeded, 0 failed |
| Full batch completion span | 61.77 s | 15.62 s |
| Per-job created-to-terminal p95 | 57.98 s | 13.04 s |
| Sampled queued-job peak | 43 | 39 |

Five workers reduced the measured full-batch completion time by about 3.95 times and per-job completion p95 by about 4.45 times. Submission p95 rose from 0.94 to 2.29 seconds and burst submission rate fell. Contention for the same host's CPU, memory, or database is a plausible explanation, but this run did not isolate the cause. The queued-job peaks came from Prometheus 15-second scrapes; these samples can miss the true peak and should not be treated as a precise comparison.

Nothing failed under the tested 50-user burst. The first measured degradation when increasing worker count was submission latency and rate, while job completion improved. This identifies a performance tradeoff, not a proven failing component. These runs targeted the API inside the Compose network before the later Nginx edge and metric-label changes; they are not measurements of the final edge path.

The final database check across both runs found 100 jobs, all succeeded, and no failed jobs. The 100 fictional users had 900 available credits in total and zero reserved credits: each started with ten demo credits and spent one. This confirms that reservations cleared for these successful load-test jobs.

Raw k6 output and JSON summaries: [one-worker text](../load-test/results/baseline.txt), [one-worker JSON](../load-test/results/baseline.json), [five-worker text](../load-test/results/five-workers.txt), [five-worker JSON](../load-test/results/five-workers.json).

## Interpretation and limits

The one-second synthetic generation delay makes the worker-count comparison practical; it does not predict real video generation time. This was one burst per configuration on a single small host. The test measured HTTP acceptance and later database outcomes, not a sustained arrival rate, production traffic mix, or end-to-end client polling latency. More runs and resource telemetry would be needed before choosing a production worker count.

After the comparison, the local `.env` was returned to `GENERATION_SECONDS=30` and the stack was scaled back to one worker. The `.env` is local and excluded from the shareable repository.
