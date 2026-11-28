from fastapi import Depends
from app.controller.UserController import UserController
from app.core.dependencies import getUserService
from app.services import UserService
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi import Response
from app.models.api_request.UserRequest import UserRequest
from typing import Optional
auth = HTTPBearer(auto_error=False)

def UserRoute(router):
    @router.get("/api/users/count")
    async def get_user_info(response : Response, is_assigned: Optional[bool] = None, service: UserService = Depends(getUserService)):
        return await UserController.getUsersInformation(service, is_assigned,response)
    
    @router.get("/api/users")
    async def get_user_info(response : Response, userService: UserService = Depends(getUserService), auth : HTTPAuthorizationCredentials = Depends(auth)):
        return await UserController.getAllUserData(response=response, auth=auth, userService=userService)
    
    @router.get("/api/users/{user_id}")
    async def get_user_info(user_id : str, response : Response, userService: UserService = Depends(getUserService), auth : HTTPAuthorizationCredentials = Depends(auth)):
        return await UserController.getUserByUserId(user_id=user_id,response=response, auth=auth, userService=userService)
    
    @router.put("/api/users")
    async def update_user_data(response : Response, userData : UserRequest, userService: UserService = Depends(getUserService), auth : HTTPAuthorizationCredentials = Depends(auth)):
        return await UserController.updateUserData(response=response, userData=userData, userService=userService, auth=auth)
    
    @router.delete("/api/users")
    async def update_user_data(response : Response, id : str, userService: UserService = Depends(getUserService), auth : HTTPAuthorizationCredentials = Depends(auth)):
        return await UserController.deleteUserData(response=response, id=id, userService=userService, auth=auth)
    