from app.services.MongoDBServices import MongoDBService
from app.models.domain.ModelEvaluation import ModelEvaluation
from app.utils.DataUtil import pydantic_dict
class ModelEvaluationRepository:
    def __init__(self, mongoDBService : MongoDBService):
        self.cotainer_name = "model_evaluation"
        self.database = mongoDBService.get_db()[self.cotainer_name]

    def create(self, model_evaluation : ModelEvaluation):
        self.database.insert_one(model_evaluation.model_dump())

    def get(self):
        return self.database.find()