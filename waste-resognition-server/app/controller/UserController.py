import json
from app.models.LoginRequestModel import LoginRequestModel
from app.services.UserService import UserService
from app.models.api_response.ResponseBody import ResponseBody
from app.models.api_response.LoginResponseModel import LoginResponseModel
from app.models.api_request.RegisterRequestModel import RegisterRequestModel
from app.models.api_response.UsersInformation import UsersInformation
from app.models.domain.ServiceResult import ServiceResult
from app.models.domain.UserModel import UserModel
from app.models.api_request.UserRequest import UserRequest
from app.models.api_response.UserResponse import UserResponse
from fastapi.security import HTTPAuthorizationCredentials
from app.core.auth import verify_jwt_access_token
from fastapi import Response, status

class UserController:
    @staticmethod
    async def getAllUserData(response : Response, auth : HTTPAuthorizationCredentials, userService : UserService):
        user_auth = verify_jwt_access_token(auth, adminonly=True)
        user_data = await userService.getAllUser()

        response.status_code = status.HTTP_200_OK if user_data else status.HTTP_500_INTERNAL_SERVER_ERROR
        return ResponseBody[list[UserResponse]](
            status=response.status_code,
            message="Berhasil mendapatkan data pengguna" if user_data else "Gagal menadpatkan data pengguna.",
            data = user_data
        )
    
    @staticmethod
    async def getUserByUserId(user_id: str, response : Response, auth : HTTPAuthorizationCredentials , userService : UserService):
        verify_jwt_access_token(auth, adminonly=True)

        user_data = await userService.getUserById(user_id=user_id)
        response.status_code = 200
        return ResponseBody[UserResponse](
            status = response.status_code,
            message= "Berhasil mendapatkan data user" if user_data else "User tidak ditemukan!",
            data = user_data
        )
    
    @staticmethod
    async def updateUserData(response : Response, userData : UserRequest, auth : HTTPAuthorizationCredentials, userService : UserService):
        verify_jwt_access_token(auth, adminonly=True)
        userData = json.loads(userData.json())
        user_data =None

        result : ServiceResult = await userService.updateUser(userData=UserModel(
            id=userData["id"] if userData["id"] else "",
            username=userData["username"] if userData["username"] else "",
            password=userData["password"] if userData["password"] else "",
            email=userData["email"] if userData["email"] else "",
            role=userData["role"] if userData["role"] else "",
            is_assigned=userData["is_assigned"] if userData["is_assigned"]  is not None else None,
        ))
        response.status_code = result.status
        return ResponseBody[list[UserResponse]](
            status=response.status_code,
            message=result.message,
            data = result.data
        )

    @staticmethod
    async def getUsersInformation(userService: UserService, is_assigned : bool, response : Response)->ResponseBody[UsersInformation]:
        total_users = await userService.getUsersInfo(is_assigned)
        print("Total users:", total_users)
        response.status_code = status.HTTP_200_OK if total_users else status.HTTP_404_NOT_FOUND
        return ResponseBody[UsersInformation](
            status=response.status_code,
            message="Users information retrieved successfully" if total_users else "Gagal mendapatkan data user",
            data=UsersInformation(total_users=total_users)
        )

    @staticmethod
    async def login(data: LoginRequestModel, userService: UserService, sessionService: UserService, response : Response)-> ResponseBody[LoginResponseModel]:
        user_data = await userService.login(data.username, data.password, sessionService)
        response.status_code = 200 if user_data else status.HTTP_401_UNAUTHORIZED 
        return ResponseBody[LoginResponseModel](
            status=response.status_code,
            message="Login successful" if user_data else "Username atau password salah !",
            data=LoginResponseModel(
                userId=str(user_data["id"]),
                authToken=user_data["token"],
                expiresAt=user_data["expiresAt"]
            ) if user_data else None
        )

    @staticmethod
    async def register(data: RegisterRequestModel, userService: UserService, auth : HTTPAuthorizationCredentials, response : Response):
        verify_jwt_access_token(auth, adminonly=True)
        registration = await userService.registerNewUser(UserModel(
            id="",
            username=data.username,
            password=data.password,
            role=data.role,
            is_assigned=data.is_assigned,
            email=data.email
        ))
        response.status_code = status.HTTP_201_CREATED if registration else status.HTTP_409_CONFLICT
        return ResponseBody[UserResponse](
            status= response.status_code,
            message= "Berhasil membuat data user baru !" if registration else "Gagal membuat pengguna baru, username sudah digunakan!",
            data={
                "id" : str(registration.inserted_id),
                "username" : data.username,
                "role" : data.role,
                "email" : data.email,
                "is_assigned" : data.is_assigned
            } if registration else None
        )
    
    @staticmethod
    async def deleteUserData(response : Response, id : str, userService : UserService , auth : HTTPAuthorizationCredentials):
        verify_jwt_access_token(auth, adminonly=True)
        deletedUser : ServiceResult = await userService.deleteUserData(id=id)
        response.status_code = deletedUser.status
        return ResponseBody(
            status=response.status_code,
            message=deletedUser.message
        )
    


