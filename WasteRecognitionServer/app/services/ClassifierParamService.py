from bson import ObjectId

from app.repositories.ClassifierParamRepository import ClassifierParamRepository
from app.models.domain.ClassifierParamModel import ClassifierParamModel
from app.services.GlobalModelInfoService import GlobalModelInfoService
from app.utils.DateTimeUtil import get_current_timestamp

class ClassifierParamService:
    def __init__(self, classifierParamRepository : ClassifierParamRepository):
        self.repository = classifierParamRepository

    async def getAllClassifierParam(self) -> list[ClassifierParamModel]:
        allParams = self.repository.getAll()
        return allParams.to_list()
    
    async def getLatestClassifierParam(self) -> ClassifierParamModel :
        latestClassifierParam = self.repository.getLatest()
        return  ClassifierParamModel(
            weights=latestClassifierParam["weights"],
            bias=latestClassifierParam["bias"]
        ) if latestClassifierParam else None
    
    async def createNewClassifierParam(self, newParam : ClassifierParamModel, globalModelInfoService : GlobalModelInfoService) -> str:
        model_info = await globalModelInfoService.getModelInfo()
        model_version = "-"
        
        if model_info and model_info.get("model_version"):
            model_version = model_info["model_version"]

        newParam = newParam.dict()
        newParam["created_at"] = get_current_timestamp()
        newParam["model_version"] = model_version
        newParam = self.repository.create(newParam=newParam)
        return newParam
    
    async def deleteClassifierParamById(self, id : str):
        if id is not None and not ObjectId.is_valid(id) : return None

        return self.repository.delete_by_id(ObjectId(id))
