from app.repositories.ModelEvaluationRepository import ModelEvaluationRepository
from app.models.domain.ModelEvaluation import ModelEvaluation
from app.services.GlobalModelInfoService import GlobalModelInfoService
from app.utils.ConfusionMatrix import ConfusionMatrix
from app.utils.DateTimeUtil import get_current_timestamp

class ModelEvaluationService:
    def __init__(self, modelEvaluationRepository : ModelEvaluationRepository ):
        self.modelEvaluationRepository = modelEvaluationRepository

    async def createModelEvaluation(self, loss:float, matrix : list[list[float]], globalModelInfoService : GlobalModelInfoService, aocs_round_id: str | None = None):
        confusion_matrix = ConfusionMatrix(matrix)
        modelInfo = await globalModelInfoService.getModelInfo()
        model_version = modelInfo["model_version"] if modelInfo and modelInfo.get("model_version") else "-"
        newEvaluation = self.modelEvaluationRepository.create(ModelEvaluation(
            accuracy=confusion_matrix.getAccuracy(),
            error_rate=confusion_matrix.getErrorRate(),
            recall=confusion_matrix.getRecall(),
            precision=confusion_matrix.getPrecision(),
            f1_score=confusion_matrix.getF1Score(),
            loss=loss,
            confusion_matrix=matrix,
            model_version=model_version,
            created_at=get_current_timestamp(),
            aocs_round_id=aocs_round_id,
        ))
        return newEvaluation
    
    async def getAllModelEvaluationData(self)->list[ModelEvaluation]:
        modelEvaluationData = self.modelEvaluationRepository.get()

        return modelEvaluationData
