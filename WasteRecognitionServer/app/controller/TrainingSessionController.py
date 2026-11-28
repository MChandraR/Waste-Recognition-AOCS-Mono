from typing import List

from fastapi.params import Depends
from fastapi.security import HTTPAuthorizationCredentials
from app.core import auth
from app.models.api_response.TrainingDataDeletionResponse import TrainingDataDeletionResponse
from app.models.api_response.TrainingStatusResponseModel import TrainingStatusResponseModel
from app.models.api_response.ResponseBody import ResponseBody
from app.models.api_response.TotalTrainingSessionCountModel import TotalTrainingSessionCountModel
from app.models.domain.ServiceResult import ServiceResult
from app.models.domain.TrainingSessionModel import TrainingSessionModel
from app.services.TrainingSessionService import TrainingSessionService
from app.services.UserService import UserService
from app.models.domain.TrainingLabelCount import TrainingLabelCount
from app.models.domain.TotalTrainingCountModel import TotalTrainingCountModel
from app.models.api_response.TrainingSessionResponse import TrainingSessionResponse
from app.core.auth import verify_jwt_access_token
from fastapi import Response, status

class TrainingSessionController:
    @staticmethod
    async def index(response: Response, status : str, trainingService: TrainingSessionService, auth: HTTPAuthorizationCredentials = Depends(auth)) -> ResponseBody[TrainingSessionModel]:
        user_auth = verify_jwt_access_token(auth)
        trainingSessionData = await trainingService.getTrainingSessionForUser(user_auth["user_id"],user_auth["role"], status)
        return ResponseBody[List[TrainingSessionModel]](
            status=200,
            message="Successfully retrieved training session data",
            data=trainingSessionData
        )

    @staticmethod
    async def isTrainingSessionOpen(trainingService: TrainingSessionService , userService : UserService, query: str = None, auth: HTTPAuthorizationCredentials = Depends(auth) ) -> ResponseBody[TrainingStatusResponseModel]:
        user_id = verify_jwt_access_token(auth)["user_id"]
        isUserAssigned = await userService.checkIfUserIsAssigned(user_id)
        isTrainingOpenforClient = not (await trainingService.checkIfSessionPendingForUser(user_id) ) and isUserAssigned is not None
        return ResponseBody[TrainingStatusResponseModel](
            status=200,
            message="Successfully retrieved training session status",
            data=TrainingStatusResponseModel(isopen= isTrainingOpenforClient)
        )
    
    @staticmethod
    async def getDistributedTrainingLabel( response : Response, auth : HTTPAuthorizationCredentials, trainingSessionService : TrainingSessionService):
        verify_jwt_access_token(auth)
        distributedTraininglabel = await trainingSessionService.getDistributedLabelFromTraining()

        response.status_code = status.HTTP_200_OK if distributedTraininglabel else  status.HTTP_400_BAD_REQUEST 

        return ResponseBody[TrainingLabelCount](
            status=response.status_code,
            message="Berhasil mendapatkan data",
            data=distributedTraininglabel
        )
    
    @staticmethod
    async def getTotalCountOfTrainingSession(response : Response, auth : HTTPAuthorizationCredentials, trainingSessionService : TrainingSessionService):
        verify_jwt_access_token(auth)

        totalTrainingCount : TotalTrainingCountModel = await trainingSessionService.getTotalCountOfTrainingSessionBasedOnStatus()

        response.status_code = status.HTTP_200_OK if totalTrainingCount else status.HTTP_500_INTERNAL_SERVER_ERROR
        return ResponseBody[TotalTrainingSessionCountModel](
            status=response.status_code,
            message="Berhasil mendapatkan total training session " if totalTrainingCount else "Gagal mendapatkan total trainign session",
            data=TotalTrainingSessionCountModel(
                total_pending=totalTrainingCount.total_pending,
                total_trained=totalTrainingCount.total_trained
            )
        )
    
    @staticmethod
    async def getTrainingProgressForAveraging(response : Response, auth : HTTPAuthorizationCredentials, trainingSessionService : TrainingSessionService):
        verify_jwt_access_token(auth, adminonly=True)
        trainingData = await trainingSessionService.getTrainingProgress()
        response.status_code = 200
        return ResponseBody[list[TrainingSessionResponse]](
            status=response.status_code ,
            message="Berhasil",
            data=trainingData
        )
    
    @staticmethod
    async def getTrainingProgress(response : Response , auth : HTTPAuthorizationCredentials, trainingSessionService : TrainingSessionService):
        progress = await trainingSessionService.checkTrainingSessionProgress()
        return progress
    
    @staticmethod
    async def deleteTrainingData(id:str, response : Response, auth : HTTPAuthorizationCredentials, trainignSessionService : TrainingSessionService):
        verify_jwt_access_token(auth, adminonly=True)
        deleted_data : ServiceResult = await trainignSessionService.deleteTrainingDataById(id=id)
        response.status_code =  deleted_data.status 
        return ResponseBody[TrainingDataDeletionResponse](
            status=response.status_code,
            message=deleted_data.message,
            data={
                "id" : id
            }
        )
