from fastapi import Response, status
from app.models.api_request.MobileLogRequest import MobileLogRequest
from app.services.MobileLogService import MobileLogService


class MobileLogController:
    @staticmethod
    async def create_log(
        data: MobileLogRequest,
        service: MobileLogService,
        response: Response,
    ):
        saved = await service.record_log(data)
        response.status_code = status.HTTP_201_CREATED
        return {
            "status": "success",
            "message": "Mobile log recorded",
            "data": saved,
        }

    @staticmethod
    async def get_logs(
        limit: int,
        service: MobileLogService,
        response: Response,
    ):
        logs = await service.get_recent_logs(limit=limit)
        response.status_code = status.HTTP_200_OK
        return {
            "status": "success",
            "count": len(logs),
            "data": logs,
        }
