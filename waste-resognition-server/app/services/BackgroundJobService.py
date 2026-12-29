import asyncio
import time
import uuid
from typing import Any, Awaitable, Callable, Dict, List, Literal, Optional

JobType = Literal["AGGREGATION", "EVALUATION"]
ProgressCallback = Callable[[int, str], None]


class BackgroundJobManager:
    def __init__(self) -> None:
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._active_by_type: Dict[str, str] = {}

    def start_job(
        self,
        job_type: JobType,
        runner: Callable[[ProgressCallback], Awaitable[Any]],
    ) -> Dict[str, Any]:
        existing_id = self._active_by_type.get(job_type)
        if existing_id and existing_id in self._jobs:
            existing = self._jobs[existing_id]
            if existing["status"] == "running":
                return {
                    "job_id": existing_id,
                    "job_type": job_type,
                    "status": "running",
                    "already_running": True,
                    "message": f"{job_type.title()} job is already running.",
                }

        job_id = str(uuid.uuid4())
        now = time.time()
        self._jobs[job_id] = {
            "job_id": job_id,
            "job_type": job_type,
            "status": "running",
            "progress_percent": 0,
            "current_step": "Starting...",
            "estimated_remaining_seconds": None,
            "started_at": now,
            "updated_at": now,
            "completed_at": None,
            "result": None,
            "error": None,
        }
        self._active_by_type[job_type] = job_id

        def update_progress(percent: int, step: str) -> None:
            job = self._jobs.get(job_id)
            if not job or job["status"] != "running":
                return
            clamped = max(0, min(100, int(percent)))
            current_time = time.time()
            elapsed = max(0.0, current_time - job["started_at"])
            eta: Optional[float] = None
            if 0 < clamped < 100 and elapsed > 0:
                eta = round(elapsed * (100 - clamped) / clamped, 1)
            elif clamped >= 100:
                eta = 0.0

            job["progress_percent"] = clamped
            job["current_step"] = step
            job["estimated_remaining_seconds"] = eta
            job["updated_at"] = current_time

        async def _execute() -> None:
            try:
                result = await runner(update_progress)
                job = self._jobs[job_id]
                job["status"] = "completed"
                job["progress_percent"] = 100
                job["current_step"] = "Completed"
                job["estimated_remaining_seconds"] = 0.0
                job["completed_at"] = time.time()
                job["updated_at"] = job["completed_at"]
                job["result"] = result
            except Exception as exc:
                job = self._jobs[job_id]
                job["status"] = "failed"
                job["current_step"] = "Failed"
                job["estimated_remaining_seconds"] = 0.0
                job["completed_at"] = time.time()
                job["updated_at"] = job["completed_at"]
                job["error"] = str(exc)
            finally:
                if self._active_by_type.get(job_type) == job_id:
                    self._active_by_type.pop(job_type, None)

        asyncio.create_task(_execute())

        return {
            "job_id": job_id,
            "job_type": job_type,
            "status": "running",
            "already_running": False,
            "message": f"{job_type.title()} job started.",
        }

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        job = self._jobs.get(job_id)
        return dict(job) if job else None

    def get_active_jobs(self) -> List[Dict[str, Any]]:
        active: List[Dict[str, Any]] = []
        for job_id in self._active_by_type.values():
            job = self._jobs.get(job_id)
            if job and job["status"] == "running":
                active.append(dict(job))
        return active


job_manager = BackgroundJobManager()
