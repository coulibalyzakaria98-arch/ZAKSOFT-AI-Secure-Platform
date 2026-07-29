import time
import uuid

# In-memory job store — fine for BackgroundTasks on a single worker process;
# jobs are lost on restart and won't work across multiple uvicorn workers.
_JOB_TTL_SECONDS = 600
_jobs: dict[str, dict] = {}


def create_job() -> str:
    _prune_expired()
    job_id = uuid.uuid4().hex
    _jobs[job_id] = {"status": "pending", "result": None, "error": None, "created_at": time.time()}
    return job_id


def set_done(job_id: str, result: dict) -> None:
    if job_id in _jobs:
        _jobs[job_id]["status"] = "done"
        _jobs[job_id]["result"] = result


def set_error(job_id: str, message: str) -> None:
    if job_id in _jobs:
        _jobs[job_id]["status"] = "error"
        _jobs[job_id]["error"] = message


def get_job(job_id: str) -> dict | None:
    return _jobs.get(job_id)


def _prune_expired() -> None:
    now = time.time()
    expired = [jid for jid, job in _jobs.items() if now - job["created_at"] > _JOB_TTL_SECONDS]
    for jid in expired:
        del _jobs[jid]
