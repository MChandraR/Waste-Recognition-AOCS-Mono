from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import Depends, Response
from app.controller.TrainingSessionController import TrainingSessionController
from app.services import TrainingSessionService
from app.core.dependencies import getTrainingSessionService, getUserService
from app.services.UserService import UserService
from typing import Optional

auth = HTTPBearer(auto_error=False)

def TrainingRoute(router):
    @router.get("/api/training")
    async def index(response : Response, status  : Optional[str] = "", trainingService: TrainingSessionService = Depends(getTrainingSessionService), auth: HTTPAuthorizationCredentials = Depends(auth)):
        return await TrainingSessionController.index(response=response, status=status, trainingService=trainingService, auth=auth)
    
    @router.delete("/api/training/{id}")
    async def index(id : str, response : Response, trainingService: TrainingSessionService = Depends(getTrainingSessionService), auth: HTTPAuthorizationCredentials = Depends(auth)):
        return await TrainingSessionController.deleteTrainingData(id=id, response=response, trainignSessionService=trainingService, auth=auth)

    @router.get("/api/training/status")
    async def isTrainingSessionOpen(query: str = None, auth: HTTPAuthorizationCredentials = Depends(auth), trainingService :TrainingSessionService= Depends(getTrainingSessionService), userService : UserService = Depends(getUserService)):
        return await TrainingSessionController.isTrainingSessionOpen(trainingService=trainingService, userService = userService, query=query, auth=auth)
    
    @router.get("/api/training/progress")
    async def isTrainingSessionOpen(response : Response, auth: HTTPAuthorizationCredentials = Depends(auth), trainingService :TrainingSessionService= Depends(getTrainingSessionService)):
        return await TrainingSessionController.getTrainingProgress(response=response,auth=auth,trainingSessionService=trainingService)
    
    @router.get("/api/training/label")
    async def getDistributedTrainingLabel(response:Response, auth : HTTPAuthorizationCredentials = Depends(auth), trainingService : TrainingSessionService = Depends(getTrainingSessionService)):
        return await TrainingSessionController.getDistributedTrainingLabel(response=response, auth=auth, trainingSessionService=trainingService)
    
    @router.get("/api/training/count")
    async def getTotalCountOfTraining(response : Response, auth : HTTPAuthorizationCredentials = Depends(auth), trainingSessionService : TrainingSessionService = Depends(getTrainingSessionService)):
        return await TrainingSessionController.getTotalCountOfTrainingSession(response=response, auth=auth, trainingSessionService=trainingSessionService)

    @router.get("/api/training/ready")
    async def getUserCountForAveraing(response : Response , auth : HTTPAuthorizationCredentials = Depends(auth), trainingSesssionService : TrainingSessionService = Depends(getTrainingSessionService)):
        return await TrainingSessionController.getTrainingProgressForAveraging(response=response, auth=auth, trainingSessionService=trainingSesssionService)