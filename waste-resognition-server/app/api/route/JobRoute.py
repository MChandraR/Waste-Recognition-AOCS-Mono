from fastapi import Response
from app.controller.JobController import JobController


def JobRoute(router):
    @router.get("/api/jobs/active")
    async def get_active_jobs(response: Response):
        return await JobController.get_active_jobs(response)

    @router.get("/api/jobs/{job_id}")
    async def get_job_status(job_id: str, response: Response):
        return await JobController.get_job_status(job_id, response)
