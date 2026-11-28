
from types import SimpleNamespace

from PIL import Image

from app.services import GlobalModelInfoService
from app.services.ClassifierParamService import ClassifierParamService
from app.services.S3_service import S3Service
from app.utils.DateTimeUtil import get_current_timestamp


class  GlobalModel():
    def __init__(self, classifierParamService : ClassifierParamService, globalModelInfoService : GlobalModelInfoService = None, s3_service : S3Service = None ):
       self.s3_service = s3_service
       self.classifierParamService = classifierParamService
       self.globalModelInfoService = globalModelInfoService
       pass


    def FederatedAveraging(self, client_state_dict):
        return True 

    def saveTorchModel(self, object_name="models/model.pth"):
       pass

    async def saveClassifierParams(self) :

        savedClassifier = SimpleNamespace(inserted_id="69e392f7771f593362a6a4ee")
        return savedClassifier


    def saveBackboneModel(self):
        return


    def getBackboneModdel(self):
        if self.s3_service:
            buffer = self.s3_service.download_obj(self.s3_service.bucket_name, "models/backbone.ptl")
            buffer.seek(0)
            return buffer
        return None


    def evaluateModel(self):
    
        
        return {
            "accuracy": 0.85,
            "confusion_matrix": [], 
            "timestamp": get_current_timestamp() 
        }   
    
    def convertWeightsToTensor(self,weightRecord):
        return []
    
    def predict(self, img_t):
        return "Predicted class index:"
        