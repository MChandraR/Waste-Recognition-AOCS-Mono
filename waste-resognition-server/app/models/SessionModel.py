from typing import Optional
from pydantic import BaseModel

class SessionModel(BaseModel):
    session_id: str
    user_id: str
    created_at: Optional[str]
    expired_at: Optional[str]