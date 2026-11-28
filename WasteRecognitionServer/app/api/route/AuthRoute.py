from fastapi import Depends
from app.controller.UserController import UserController
from app.core.dependencies import getSessionService, getUserService
from app.models.LoginRequestModel import LoginRequestModel
from app.models.api_request.RegisterRequestModel import RegisterRequestModel
from app.services import SessionService, UserService
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi import Response

auth = HTTPBearer(auto_error=False)

def AuthRoute(router):
    @router.post("/api/auth/login")
    async def login(data: LoginRequestModel, response : Response,  service: UserService = Depends(getUserService), sessionService: SessionService = Depends(getSessionService)):
        return await UserController.login(data, service, sessionService, response)
    
    @router.post("/api/auth/register")
    async def register(data: RegisterRequestModel, response : Response, service: UserService = Depends(getUserService), auth : HTTPAuthorizationCredentials = Depends(auth)):
        return await UserController.register(data, service, auth, response)
