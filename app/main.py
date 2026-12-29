import json
import logging
import os
import uuid
from datetime import datetime, timezone
from urllib.parse import urlparse
from fastapi import FastAPI, Header, HTTPException, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from redis import Redis
from rq import Queue, Worker
from app.db import connect
from app.credits import fail_job
from app.worker import generate
from app.jsonlog import configure_json_logging

configure_json_logging()
log = logging.getLogger("api")
app = FastAPI(title="EDXSO DevSecOps Demo", version="1.0.0")
requests = Counter("http_requests_total", "HTTP requests", ["route", "method", "status"])
latency = Histogram("http_request_duration_seconds", "Request duration", ["route"])
job_events = Counter("generation_jobs_total", "Generation jobs created")
queue_depth = Gauge("generation_queue_depth", "Jobs waiting in Redis")
job_failures = Gauge("generation_job_failures_recent", "Failed jobs updated in the last five minutes")
worker_count = Gauge("generation_worker_count", "Workers currently registered for generation queue")
frontend_config_valid = Gauge("frontend_config_valid", "1 when frontend API base is safe for remote clients")
redis = Redis.from_url(os.getenv("REDIS_URL", "redis://redis:6379/0"))
queue = Queue("generation", connection=redis, default_timeout=180)

class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=500)
    simulate_failure: bool = False

@app.get("/", include_in_schema=False)
def demo_page():
    return FileResponse("web/index.html")

def user_id_from(x_user_id: str | None):
    if not x_user_id or len(x_user_id) > 128:
        raise HTTPException(401, "Provide X-User-ID for this local demo")
    return x_user_id

def metric_route(path: str) -> str:
    if path.startswith("/api/jobs/"):
        return "/api/jobs/{id}/retry" if path.endswith("/retry") else "/api/jobs/{id}"
    return path

@app.middleware("http")
async def measure(request, call_next):
    start = datetime.now(timezone.utc)
    response = await call_next(request)
    route = metric_route(request.url.path)
    requests.labels(route, request.method, str(response.status_code)).inc()
    latency.labels(route).observe((datetime.now(timezone.utc)-start).total_seconds())
    request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
    response.headers["X-Request-ID"] = request_id
    log.info(json.dumps({"event":"http_request", "request_id":request_id, "method":request.method, "route":route, "status":response.status_code}))
    return response

@app.get("/health")
def health():
    redis.ping()
    with connect() as conn:
        conn.execute("SELECT 1")
    return {"status":"ok", "worker_queue":"generation"}

@app.get("/api/client-config")
def client_config():
    return {"api_base": os.getenv("FRONTEND_API_BASE", "/api")}

@app.get("/metrics")
def metrics():
    queue_depth.set(queue.count)
    worker_count.set(len(Worker.all(connection=redis)))
    api_base = os.getenv("FRONTEND_API_BASE", "/api")
    hostname = urlparse(api_base).hostname
    frontend_config_valid.set(0 if hostname in ("localhost", "127.0.0.1", "::1") else 1)
    with connect() as conn:
        recent_failures = conn.execute("SELECT count(*) AS n FROM jobs WHERE status='failed' AND updated_at > now() - interval '5 minutes'").fetchone()["n"]
    job_failures.set(recent_failures)
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/api/account")
def account(x_user_id: str | None = Header(default=None)):
    user = user_id_from(x_user_id)
    with connect() as conn:
        conn.execute("INSERT INTO accounts(user_id) VALUES (%s) ON CONFLICT DO NOTHING", (user,))
        row = conn.execute("SELECT user_id, available_credits, reserved_credits FROM accounts WHERE user_id=%s", (user,)).fetchone()
    return row

@app.post("/api/generate", status_code=202)
def create_job(body: GenerateRequest, response: Response, idempotency_key: str = Header(min_length=8, max_length=128), x_user_id: str | None = Header(default=None)):
    user = user_id_from(x_user_id)
    job_id = str(uuid.uuid4())
    with connect() as conn:
        conn.execute("INSERT INTO accounts(user_id) VALUES (%s) ON CONFLICT DO NOTHING", (user,))
        conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (user + ":" + idempotency_key,))
        existing = conn.execute("SELECT id,status FROM jobs WHERE user_id=%s AND idempotency_key=%s", (user,idempotency_key)).fetchone()
        if existing:
            response.headers["Location"] = f"/api/jobs/{existing['id']}"
            return {"job_id":str(existing["id"]), "status":existing["status"], "idempotent_replay":True}
        account = conn.execute("UPDATE accounts SET available_credits=available_credits-1, reserved_credits=reserved_credits+1 WHERE user_id=%s AND available_credits > 0 RETURNING user_id", (user,)).fetchone()
        if not account:
            raise HTTPException(402, "No available demo credits")
        conn.execute("INSERT INTO jobs(id,user_id,idempotency_key,status,simulate_failure) VALUES (%s,%s,%s,'queued',%s)", (job_id,user,idempotency_key,body.simulate_failure))
    try:
        queue.enqueue(generate, job_id, job_id=job_id, retry=None)
    except Exception:
        log.exception(json.dumps({"event":"enqueue_failed", "job_id":job_id, "user_id":user}))
        fail_job(job_id, "QUEUE_UNAVAILABLE")
        raise HTTPException(503, "Generation queue unavailable; credit released")
    job_events.inc()
    response.headers["Location"] = f"/api/jobs/{job_id}"
    log.info(json.dumps({"event":"job_queued", "job_id":job_id, "user_id":user}))
    return {"job_id":job_id, "status":"queued", "poll":"/api/jobs/"+job_id}

@app.get("/api/jobs/{job_id}")
def get_job(job_id: uuid.UUID, x_user_id: str | None = Header(default=None)):
    user = user_id_from(x_user_id)
    with connect() as conn:
        row = conn.execute("SELECT id,status,error_code,created_at,updated_at FROM jobs WHERE id=%s AND user_id=%s", (job_id,user)).fetchone()
    if not row:
        raise HTTPException(404, "Job not found")
    return {**row, "id":str(row["id"])}

@app.post("/api/jobs/{job_id}/retry", status_code=202)
def retry_job(job_id: uuid.UUID, x_user_id: str | None = Header(default=None)):
    user = user_id_from(x_user_id)
    with connect() as conn:
        row = conn.execute("SELECT status FROM jobs WHERE id=%s AND user_id=%s FOR UPDATE", (job_id,user)).fetchone()
        if not row:
            raise HTTPException(404, "Job not found")
        if row["status"] != "failed":
            raise HTTPException(409, "Only failed jobs can be retried")
        reserved = conn.execute("UPDATE accounts SET available_credits=available_credits-1,reserved_credits=reserved_credits+1 WHERE user_id=%s AND available_credits > 0 RETURNING user_id", (user,)).fetchone()
        if not reserved:
            raise HTTPException(402, "No available demo credits")
        conn.execute("UPDATE jobs SET status='queued', error_code=NULL, simulate_failure=false, updated_at=now() WHERE id=%s", (job_id,))
    try:
        queue.enqueue(generate, str(job_id), job_id=str(job_id)+"-retry-"+str(uuid.uuid4()))
    except Exception:
        log.exception(json.dumps({"event":"retry_enqueue_failed", "job_id":str(job_id), "user_id":user}))
        fail_job(str(job_id), "QUEUE_UNAVAILABLE")
        raise HTTPException(503, "Generation queue unavailable; credit released")
    return {"job_id":str(job_id), "status":"queued"}
