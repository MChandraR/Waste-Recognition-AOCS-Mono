from app.models.SessionModel import SessionModel
from app.repositories.SessionRepository import SessionRepository
from app.utils.DateTimeUtil import get_current_timestamp, get_future_timestamp
from app.core.auth import create_jwt_access_token

class SessionService:
    def __init__(self, sessionRepository: SessionRepository):
        self.sessionRepository = sessionRepository

    def fetchAllSessions(self):
        return self.sessionRepository.fetchAll()
    
    async def createSession(self, user_id: str, user_role : str):
        jwt_access_token = create_jwt_access_token(data={"user_id": user_id, "role" : user_role})
        newSession = await self.sessionRepository.createSession(
            user_id=user_id,
            token=jwt_access_token["token"],
            created_at=get_current_timestamp(),
            expires_at=int(jwt_access_token["expires_at"])
        )

        if newSession:
            return newSession
        return None