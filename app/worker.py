import json
import logging
import os
import time
from app.db import connect
from app.credits import fail_job, succeed_job
from app.jsonlog import configure_json_logging

configure_json_logging()
log = logging.getLogger("worker")

def generate(job_id: str):
    with connect() as conn:
        row = conn.execute("UPDATE jobs SET status='running', updated_at=now() WHERE id=%s AND status='queued' RETURNING user_id, simulate_failure", (job_id,)).fetchone()
    if not row:
        return
    log.info(json.dumps({"event":"job_started", "job_id":job_id, "user_id":row["user_id"]}))
    try:
        time.sleep(max(1, min(int(os.getenv("GENERATION_SECONDS", "30")), 90)))
        if row["simulate_failure"]:
            raise RuntimeError("Synthetic generation failure for local demonstration")
        if not succeed_job(job_id):
            log.info(json.dumps({"event":"job_already_resolved", "job_id":job_id}))
            return
        log.info(json.dumps({"event":"job_succeeded", "job_id":job_id, "user_id":row["user_id"]}))
    except Exception:
        log.exception(json.dumps({"event":"generation_failed", "job_id":job_id, "user_id":row["user_id"]}))
        fail_job(job_id, "GENERATION_FAILED")
        raise
