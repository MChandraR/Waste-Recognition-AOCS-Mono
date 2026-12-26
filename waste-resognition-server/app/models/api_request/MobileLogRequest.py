from typing import Any, Dict, Literal, Optional
from pydantic import BaseModel, Field


class MobileLogRequest(BaseModel):
    log_type: Literal["CRASH", "ERROR"] = Field(default="ERROR", description="Type of mobile log: CRASH or ERROR")
    message: str = Field(..., min_length=1, description="Error or crash summary message")
    stack_trace: Optional[str] = Field(default=None, description="Full exception stack trace")
    device_info: Optional[Dict[str, Any]] = Field(default=None, description="Device metadata (model, os_version, etc.)")
    app_version: Optional[str] = Field(default=None, description="Android app versionName / versionCode")
    user_id: Optional[str] = Field(default=None, description="Optional user identifier")
    screen: Optional[str] = Field(default=None, description="Screen or component where error occurred")
    timestamp: Optional[int] = Field(default=None, description="Client timestamp in epoch milliseconds")
