from fastapi import Request
from app.repositories.TrainingRepository import TrainingRepository
from app.services.TrainingSessionService import TrainingSessionService
from app.services.MongoDBServices import MongoDBService
from app.repositories.UserRepository import UserRepository
from app.repositories.SessionRepository import SessionRepository
from app.repositories.GlobalModelInfoRepository import GlobalModelInfoRepository
from app.repositories.ModelEvaluationRepository import ModelEvaluationRepository
from app.services.UserService import UserService
from app.services.SessionService import SessionService
from app.services.GlobalModelInfoService import GlobalModelInfoService
from app.repositories.GlobalWeightsRepository import GlobalWeightsRepository
from app.services.GlobalModelService import GlobalModelService
from app.services.GoogleCloudService import GoogleCloudService
from app.services.DatasetService import DatasetService
from app.services.ModelEvaluationService import ModelEvaluationService
from app.services.S3_service import S3Service
from app.services.ClassifierParamService import ClassifierParamService
from app.repositories.AOCSRoundRepository import AOCSRoundRepository
from app.services.AOCSService import AOCSService
from app.repositories.MobileLogRepository import MobileLogRepository
from app.services.MobileLogService import MobileLogService

def getMongoDBService(request: Request) -> MongoDBService:
    return request.app.state.mongo_service

def getS3Service(request : Request) -> S3Service: 
    return request.app.state.s3_service 

def getUserService(request : Request) -> UserService:
    mongo_service = getMongoDBService(request)
    user_repository = UserRepository(mongo_service)
    return UserService(user_repository)

def getSessionService(request : Request) -> SessionService:
    mongo_service = getMongoDBService(request)
    sessionRepository = SessionRepository(mongo_service)
    return SessionService(sessionRepository)

def getGlobalModel(request : Request):
    return request.app.state.global_model


def getGlobalModelService(request : Request):
    mongo_service = getMongoDBService(request)
    globalWeightRepository = GlobalWeightsRepository(mongo_service)  # Placeholder for GlobalWeightRepository(mongo_service)
    return GlobalModelService(globalWeightRepository= globalWeightRepository)

def getGlobalModelInfoService(request : Request):
    mongo_service = getMongoDBService(request)
    globalModelInfoRepository = GlobalModelInfoRepository(mongo_service) 
    return GlobalModelInfoService(globalModelInfoRepository= globalModelInfoRepository)

def getDatasetService(request : Request):
    google_cloud_service = request.app.state.google_cloud_service
    return DatasetService(google_cloud_service= google_cloud_service, s3_service=request.app.state.s3_service)

def getTrainingSessionService(request : Request):
    mongo_service = getMongoDBService(request)
    trainingRepository = TrainingRepository(mongo_service)
    return TrainingSessionService(training_repository=trainingRepository)

def getTrainigRepository(request : Request):
    mongo_service = getMongoDBService(request)
    return TrainingRepository(mongo_service)

def getModelEvaluationService(request: Request)->ModelEvaluationService:
    mongo_service = getMongoDBService(request)
    modelEvaluationRepository = ModelEvaluationRepository(mongoDBService=mongo_service)
    return ModelEvaluationService(modelEvaluationRepository=modelEvaluationRepository)

def getClassifierParamService(request:Request):
    return request.app.state.classifier_param_service

def getAOCSService(request: Request) -> AOCSService:
    mongo_service = getMongoDBService(request)
    aocs_repository = AOCSRoundRepository(mongoDBService=mongo_service)
    return AOCSService(aocs_round_repository=aocs_repository)

def getMobileLogService(request: Request) -> MobileLogService:
    mongo_service = getMongoDBService(request)
    mobile_log_repository = MobileLogRepository(mongoDBService=mongo_service)
    return MobileLogService(mobile_log_repository=mobile_log_repository)
