import time
from typing import Any, Dict, List
from app.models.api_request.MobileLogRequest import MobileLogRequest
from app.repositories.MobileLogRepository import MobileLogRepository


class MobileLogService:
    def __init__(self, mobile_log_repository: MobileLogRepository):
        self.mobile_log_repository = mobile_log_repository

    async def record_log(self, payload: MobileLogRequest) -> Dict[str, Any]:
        now_ms = int(time.time() * 1000)
        log_doc = {
            "log_type": payload.log_type,
            "message": payload.message,
            "stack_trace": payload.stack_trace,
            "device_info": payload.device_info or {},
            "app_version": payload.app_version,
            "user_id": payload.user_id,
            "screen": payload.screen,
            "client_timestamp": payload.timestamp or now_ms,
            "created_at": now_ms,
        }
        return await self.mobile_log_repository.create_log(log_doc)

    async def get_recent_logs(self, limit: int = 50) -> List[Dict[str, Any]]:
        safe_limit = max(1, min(limit, 200))
        return await self.mobile_log_repository.fetch_recent_logs(limit=safe_limit)
