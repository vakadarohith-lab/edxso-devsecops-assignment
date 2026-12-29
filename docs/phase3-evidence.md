# Phase 3 monitoring verification (29 December 2026, IST)

Environment: the local Docker Compose stack with fictional data. Prometheus scrapes every 15 seconds and evaluates alert rules every 15 seconds. Grafana uses its provisioned Prometheus datasource.

| Check | Observed result |
|---|---|
| Scrape targets | `studio-api` and `prometheus` were up. |
| Dashboard | Request rate, 5xx rate, p95 latency, queue depth, jobs created, registered workers, frontend config validity and recent job failures displayed live values. See [dashboard screenshot](../screenshots/grafana-dashboard.png). |
| App log | API request entries were JSON with timestamp, level, route, status and request ID. Framework and RQ CLI lines remain in their native format. |
| Localhost incident drill | Set `FRONTEND_API_BASE=http://localhost:8000/api` in the ignored local `.env` and recreated only the API. `frontend_config_valid` changed to `0`. The `FrontendPointsToLocalhost` alert entered pending at 10:49:39 IST and was observed firing by 10:50:56 IST, about 2 minutes 8 seconds after the configuration change at 10:48:49 IST. This meets the five-minute detection target in this local drill. See [firing alert screenshot](../screenshots/frontend-localhost-alert.png). |
| Recovery | Restored `FRONTEND_API_BASE=/api` and recreated the API. The metric returned to `1`; the alert was inactive with zero active instances at 10:52:06 IST. |

The alert is an in-app Prometheus rule. Notification delivery is not configured in this prototype. A production deployment needs an Alertmanager or Grafana contact point and a tested notification route. The localhost rule checks the served runtime API base; a production release should also run a browser synthetic Generate flow from outside the hosting machine.
