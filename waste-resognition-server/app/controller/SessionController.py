from app.services.SessionService import SessionService

class SessionController:
    @staticmethod
    async def getAllSession(sessionService: SessionService):
        return await sessionService.fetchAllSessions()  