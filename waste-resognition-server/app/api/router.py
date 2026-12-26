from fastapi import APIRouter
from app.controller.SessionController import SessionController
from app.services.SessionService import SessionService
from fastapi import Depends
from app.core.dependencies import  getSessionService
from app.api.route.GlobalModelRoute import GlobalModelRoute
from app.api.route.AuthRoute import AuthRoute
from app.api.route.UserRoute import UserRoute
from app.api.route.TrainingRoute import TrainingRoute
from app.api.route.FileStreamRoute import FileStreamRoute
from app.api.route.ModelEvaluationRoute import ModelEvaluationRoute
from app.api.route.AOCSRoute import AOCSRoute
from app.api.route.MobileLogRoute import MobileLogRoute
from app.api.route.JobRoute import JobRoute

router = APIRouter()

#Route for session data
@router.get("/sessions")
async def get_sessions(service: SessionService = Depends(getSessionService)):
    return await SessionController.getAllSession(service)

#Handle route for global model info
GlobalModelRoute(router)
#Handle route for authentication
AuthRoute(router)
FileStreamRoute(router)
UserRoute(router)
TrainingRoute(router)
ModelEvaluationRoute(router)
AOCSRoute(router)
MobileLogRoute(router)
JobRoute(router)

# @router.get("/{path_name:path}")
# async def catch_all(request: Request, path_name: str):
#     return {
#         "message": "Debug Routing",
#         "path_param_received": path_name,
#         "full_url": str(request.url),
#         "base_url": str(request.base_url),
#         "root_path": request.scope.get("root_path"),
#         "headers": dict(request.headers)
#     }