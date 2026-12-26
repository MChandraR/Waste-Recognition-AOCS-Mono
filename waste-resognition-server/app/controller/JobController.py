from fastapi import Response, status
from app.services.BackgroundJobService import job_manager


class JobController:
    @staticmethod
    async def get_job_status(job_id: str, response: Response):
        job = job_manager.get_job(job_id)
        if not job:
            response.status_code = status.HTTP_404_NOT_FOUND
            return {
                "status": "error",
                "message": f"Job '{job_id}' not found",
            }
        response.status_code = status.HTTP_200_OK
        return {
            "status": "success",
            "data": job,
        }

    @staticmethod
    async def get_active_jobs(response: Response):
        jobs = job_manager.get_active_jobs()
        response.status_code = status.HTTP_200_OK
        return {
            "status": "success",
            "count": len(jobs),
            "data": jobs,
        }
