"""Background worker process that drains the PolicyDesk job queue."""

from __future__ import annotations

import logging
import time

from dotenv import load_dotenv

from app.config import load_settings
from app.ingest import ingest_document
from app.jobs import Job, JobQueue
from app.observability import setup_logging
from app.services import Services, build_services

log = logging.getLogger("policydesk.worker")


def handle(services: Services, job: Job) -> None:
    """Execute one claimed background job."""
    if job.kind == "ingest":
        ingest_document(
            services.db,
            services.embedder,
            job.tenant_id,
            "worker",
            str(job.payload["id"]),
            str(job.payload["title"]),
            str(job.payload["department"]),
            str(job.payload["body"]),
            services.clock(),
        )
        return
    raise ValueError(f"Unknown job kind: {job.kind}")


def run_once(services: Services, queue: JobQueue) -> bool:
    """Claim and run at most one job; return True if a job was processed."""
    job = queue.claim()
    if job is None:
        return False
    try:
        handle(services, job)
    except Exception as error:
        status = queue.fail(job.id, type(error).__name__)
        log.warning("job failed", extra={"fields": {"job": job.id, "status": status}})
    else:
        queue.complete(job.id)
        log.info("job done", extra={"fields": {"job": job.id}})
    return True


def main() -> None:
    """Run the worker loop until interrupted."""
    load_dotenv()
    setup_logging()
    services = build_services(load_settings())
    queue = JobQueue(services.db, services.clock)
    try:
        while True:
            if not run_once(services, queue):
                time.sleep(1.0)
    except KeyboardInterrupt:
        log.info("worker stopped")
        return


if __name__ == "__main__":
    main()
