import http from 'k6/http';
import { check } from 'k6';
export const options = {
  scenarios: { concurrent_submitters: { executor: 'per-vu-iterations', vus: 50, iterations: 1, maxDuration: '30s' } },
  thresholds: { checks: ['rate==1'], http_req_failed: ['rate==0'] }
};
const base = __ENV.BASE_URL || 'http://localhost:8000';
const runId = __ENV.RUN_ID || 'manual';
export default function () {
  const user = `load-${runId}-${__VU}`;
  const key = `${runId}-${__VU}-${__ITER}-${Date.now()}`;
  const r = http.post(`${base}/api/generate`, JSON.stringify({prompt:'synthetic load test'}), {headers:{'Content-Type':'application/json','X-User-ID':user,'Idempotency-Key':key}});
  check(r, {'job accepted': x => x.status === 202});
}
