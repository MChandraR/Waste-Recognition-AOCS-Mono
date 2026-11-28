from app.repositories.GlobalModelInfoRepository import GlobalModelInfoRepository
from app.models.api_response.GlobalModelInfoModel import GlobalModelInfoModel

class GlobalModelInfoService:
    def __init__(self, globalModelInfoRepository: GlobalModelInfoRepository):
        self.globalModelInfoRepository = globalModelInfoRepository
        global_model_info = globalModelInfoRepository.get_global_model_info()
        if global_model_info == None or global_model_info == {}:
            global_model_info : GlobalModelInfoModel = GlobalModelInfoModel(
                model_name="EfficientNet-B0",
                model_version="1.0.0",
                accuracy="-",
                last_updated="-",
                id=global_model_info.get("id", "") if global_model_info else ""
            )
            globalModelInfoRepository.create_global_model_info(global_model_info)

    
    async def getModelInfo(self) -> GlobalModelInfoModel :
        return self.globalModelInfoRepository.get_global_model_info()

    async def updateModelInfo(self, new_info: GlobalModelInfoModel) -> GlobalModelInfoModel:
        updated_info = self.globalModelInfoRepository.update_global_model_info(new_info if type(new_info) is dict else new_info.model_dump())
        return updated_info