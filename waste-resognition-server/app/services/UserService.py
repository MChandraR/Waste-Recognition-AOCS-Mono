from app.repositories.UserRepository import UserRepository
from app.core.security import verify_password
from app.helper.UserError import InvalidCredentialsError, UserAlreadyExistsError
from app.services.SessionService import SessionService
from app.core.security import hash_password
from app.utils.DataUtil import pydantic_dict
from app.models.domain.ServiceResult import ServiceResult
from app.models.domain.UserModel import UserModel
from app.core.security import hash_password
from bson import ObjectId

class UserService():
    def __init__(self, userRepository: UserRepository):
        super().__init__()
        self.userRepository = userRepository

    async def checkIfUserIsAssigned(self, user_id):
        return self.userRepository.fetchByQuery({
            "_id" : ObjectId(user_id),
            "is_assigned" : True
        })
    
    async def getUserById(self, user_id : str):
        if user_id == "" or not ObjectId.is_valid(user_id)  : return None
        return self.userRepository.fetchByField("_id", ObjectId(user_id))

    async def getUsersInfo(self, is_assigned):
        filter = {
           
        }
        if is_assigned  is not None: filter["is_assigned"] = is_assigned
        userCount = self.userRepository.countUsers(filter)
        return userCount


    async def getAllUser(self) -> list[UserModel]:
        userData = self.userRepository.fetchAll().to_list()
        return [
            UserModel(
                id=str(x["_id"]),
                username=x.get("username", ""),
                password="",
                email=x.get("email", ""),
                role=x.get("role", "user"),
                is_assigned=bool(x.get("is_assigned", False)),
            ).dict()
            for x in userData
        ]

    async def updateUser(self, userData: UserModel) -> ServiceResult:
        if userData.id == "" or not ObjectId.is_valid(userData.id):
            return ServiceResult(status=400, message="ID Tidak ditemukan atau tidak valid")

        if userData.username != "":
            existing = self.userRepository.fetchByField("username", userData.username)
            if existing is not None and str(existing["_id"]) != str(userData.id):
                return ServiceResult(status=403, message="Username telah ada")

        filter_query = {"_id": ObjectId(userData.id)}
        update_data = {}
        if userData.username != "":
            update_data["username"] = userData.username
        if userData.password != "":
            update_data["password"] = hash_password(userData.password)
        if userData.email != "":
            update_data["email"] = userData.email
        if userData.role != "":
            update_data["role"] = userData.role
        if userData.is_assigned is not None:
            update_data["is_assigned"] = bool(userData.is_assigned)

        self.userRepository.updateUser(filter_query, {"$set": update_data})
        updated_doc = self.userRepository.fetchByField("_id", ObjectId(userData.id))
        if not updated_doc:
            return ServiceResult(status=404, message="User tidak ditemukan")
        updated_response = {
            "id": str(updated_doc["_id"]),
            "username": updated_doc.get("username", ""),
            "email": updated_doc.get("email", ""),
            "role": updated_doc.get("role", "user"),
            "is_assigned": bool(updated_doc.get("is_assigned", False)),
        }
        return ServiceResult(
            status=200,
            message="Berhasil mengupdate data user",
            data=updated_response,
        )
    
    async def fetchUserByUsername(self, username: str):
        return self.userRepository.fetchByField("username", username)
    
    async def login(self, username: str, password: str, sessionService: SessionService):
        userData = self.userRepository.fetchByField("username", username)
        userData = pydantic_dict(userData) if userData else None
        if userData and verify_password(password, userData["password"]):
            newSession = await sessionService.createSession(userData["id"], userData["role"])
            userData["token"] = newSession["token"] 
            userData["expiresAt"] = newSession["expires_at"]
            return userData
        return None
    
    async def registerNewUser(self, userData: UserModel) :
        isUserAlreadyExits = self.userRepository.fetchByField("username", userData.username)
        if isUserAlreadyExits:  return False
        userData.password = hash_password(userData.password)
        newUserData = self.userRepository.createUser(userData.dict())
        return newUserData
    
    async def deleteUserData(self, id : str):
        if id is None or not ObjectId.is_valid(id):  return ServiceResult(status  = 400,message = "Id tidak valid")
        
        filter = { "_id" : ObjectId(id)}
        self.userRepository.deleteUser(filter=filter)

        return ServiceResult(
            status=200,
            message="Berhasil menghapus data pengguna !"
        )
       
