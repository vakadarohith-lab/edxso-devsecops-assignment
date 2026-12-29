"""Release credits for jobs abandoned by crashed workers or lost queue messages."""

import json
import os
from app.db import connect
from app.credits import fail_job


def main():
    minutes = max(5, int(os.getenv("STALE_JOB_MINUTES", "15")))
    with connect() as conn:
        rows = conn.execute(
            "SELECT id FROM jobs WHERE status IN ('queued','running') "
            "AND updated_at < now() - (%s * interval '1 minute') "
            "ORDER BY updated_at LIMIT 100",
            (minutes,),
        ).fetchall()
    released = [str(row["id"]) for row in rows if fail_job(str(row["id"]), "ABANDONED_JOB")]
    print(json.dumps({"stale_threshold_minutes": minutes, "released_job_ids": released}))


if __name__ == "__main__":
    main()
