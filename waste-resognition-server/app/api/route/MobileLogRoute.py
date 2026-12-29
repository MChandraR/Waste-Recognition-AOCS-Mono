from fastapi import Depends, Query, Response
from app.controller.MobileLogController import MobileLogController
from app.core.dependencies import getMobileLogService
from app.models.api_request.MobileLogRequest import MobileLogRequest
from app.services.MobileLogService import MobileLogService


def MobileLogRoute(router):
    @router.post("/api/logs/mobile")
    async def create_mobile_log(
        data: MobileLogRequest,
        response: Response,
        service: MobileLogService = Depends(getMobileLogService),
    ):
        return await MobileLogController.create_log(data, service, response)

    @router.get("/api/logs/mobile")
    async def get_mobile_logs(
        response: Response,
        limit: int = Query(default=50, ge=1, le=200),
        service: MobileLogService = Depends(getMobileLogService),
    ):
        return await MobileLogController.get_logs(limit, service, response)
