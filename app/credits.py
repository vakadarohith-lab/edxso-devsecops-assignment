"""Idempotent credit transitions for one job at a time."""

from app.db import connect


def fail_job(job_id: str, error_code: str) -> bool:
    """Release a reservation once, including after enqueue failure or a crashed worker."""
    with connect() as conn:
        job = conn.execute(
            "SELECT user_id, status FROM jobs WHERE id=%s FOR UPDATE", (job_id,)
        ).fetchone()
        if not job or job["status"] not in ("queued", "running"):
            return False
        account = conn.execute(
            "UPDATE accounts SET reserved_credits=reserved_credits-1, "
            "available_credits=available_credits+1 "
            "WHERE user_id=%s AND reserved_credits > 0 RETURNING user_id",
            (job["user_id"],),
        ).fetchone()
        if not account:
            raise RuntimeError(f"Missing credit reservation for job {job_id}")
        conn.execute(
            "UPDATE jobs SET status='failed', error_code=%s, updated_at=now() WHERE id=%s",
            (error_code, job_id),
        )
    return True


def succeed_job(job_id: str) -> bool:
    """Consume a reservation once. A replayed worker does not charge twice."""
    with connect() as conn:
        job = conn.execute(
            "SELECT user_id, status FROM jobs WHERE id=%s FOR UPDATE", (job_id,)
        ).fetchone()
        if not job or job["status"] != "running":
            return False
        account = conn.execute(
            "UPDATE accounts SET reserved_credits=reserved_credits-1 "
            "WHERE user_id=%s AND reserved_credits > 0 RETURNING user_id",
            (job["user_id"],),
        ).fetchone()
        if not account:
            raise RuntimeError(f"Missing credit reservation for job {job_id}")
        conn.execute(
            "UPDATE jobs SET status='succeeded', updated_at=now() WHERE id=%s", (job_id,)
        )
    return True
