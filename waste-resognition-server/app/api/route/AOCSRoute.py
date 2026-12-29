from typing import Optional
from fastapi import Depends, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.controller.AOCSController import AOCSController
from app.core.dependencies import (
    getAOCSService,
    getGlobalModel,
    getGlobalModelInfoService,
    getS3Service,
    getUserService,
)
from app.models.api_request.AOCSNormRequestModel import (
    AOCSConfigRequestModel,
    AOCSNormRequestModel,
    AOCSSelectRequestModel,
)
from app.services.AOCSService import AOCSService
from app.services.GlobalModelInfoService import GlobalModelInfoService
from app.services.UserService import UserService

security = HTTPBearer(auto_error=False)


from pydantic import BaseModel


class AOCSRoundNameRequest(BaseModel):
    round_name: str


def AOCSRoute(router):
    @router.post("/api/aocs/norm")
    async def submit_aocs_norm(
        response: Response,
        payload: AOCSNormRequestModel,
        aocs_service: AOCSService = Depends(getAOCSService),
        user_service: UserService = Depends(getUserService),
        global_model_info_service: GlobalModelInfoService = Depends(getGlobalModelInfoService),
        auth: HTTPAuthorizationCredentials = Depends(security),
    ):
        return await AOCSController.submit_norm(
            response=response,
            payload=payload,
            aocs_service=aocs_service,
            user_service=user_service,
            global_model_info_service=global_model_info_service,
            auth=auth,
        )

    @router.get("/api/aocs/status")
    async def get_aocs_status(
        response: Response,
        aocs_service: AOCSService = Depends(getAOCSService),
        user_service: UserService = Depends(getUserService),
        auth: HTTPAuthorizationCredentials = Depends(security),
    ):
        return await AOCSController.get_client_status(
            response=response,
            aocs_service=aocs_service,
            user_service=user_service,
            auth=auth,
        )

    @router.post("/api/aocs/round/select")
    async def trigger_aocs_selection(
        response: Response,
        payload: Optional[AOCSSelectRequestModel] = None,
        aocs_service: AOCSService = Depends(getAOCSService),
        auth: HTTPAuthorizationCredentials = Depends(security),
    ):
        return await AOCSController.trigger_selection(
            response=response,
            aocs_service=aocs_service,
            payload=payload,
            auth=auth,
        )

    @router.get("/api/aocs/round/current")
    async def get_current_aocs_round(
        response: Response,
        include_archive: bool = False,
        aocs_service: AOCSService = Depends(getAOCSService),
        auth: HTTPAuthorizationCredentials = Depends(security),
    ):
        return await AOCSController.get_current_round(
            response=response,
            aocs_service=aocs_service,
            auth=auth,
            include_archive=include_archive,
        )

    @router.post("/api/aocs/round/reset")
    async def reset_aocs_round(
        response: Response,
        aocs_service: AOCSService = Depends(getAOCSService),
        s3_service = Depends(getS3Service),
        global_model = Depends(getGlobalModel),
        global_model_info_service: GlobalModelInfoService = Depends(getGlobalModelInfoService),
        auth: HTTPAuthorizationCredentials = Depends(security),
    ):
        return await AOCSController.reset_rounds(
            response=response,
            aocs_service=aocs_service,
            s3_service=s3_service,
            global_model=global_model,
            global_model_info_service=global_model_info_service,
            auth=auth,
        )

    @router.delete("/api/aocs/round/participant/{user_id}")
    async def remove_aocs_participant(
        user_id: str,
        response: Response,
        round_id: Optional[str] = None,
        aocs_service: AOCSService = Depends(getAOCSService),
        auth: HTTPAuthorizationCredentials = Depends(security),
    ):
        return await AOCSController.remove_participant(
            response=response,
            user_id=user_id,
            aocs_service=aocs_service,
            round_id=round_id,
            auth=auth,
        )

    @router.get("/api/aocs/rounds")
    async def list_aocs_rounds(
        response: Response,
        search: Optional[str] = None,
        limit: int = 50,
        aocs_service: AOCSService = Depends(getAOCSService),
        auth: HTTPAuthorizationCredentials = Depends(security),
    ):
        return await AOCSController.list_rounds(
            response=response,
            aocs_service=aocs_service,
            search=search,
            limit=limit,
            auth=auth,
        )

    @router.get("/api/aocs/round/{round_id}/details")
    async def get_aocs_round_details(
        round_id: str,
        response: Response,
        aocs_service: AOCSService = Depends(getAOCSService),
        auth: HTTPAuthorizationCredentials = Depends(security),
    ):
        return await AOCSController.get_round_details(
            response=response,
            round_id=round_id,
            aocs_service=aocs_service,
            auth=auth,
        )

    @router.put("/api/aocs/round/{round_id}/name")
    async def rename_aocs_round(
        round_id: str,
        payload: AOCSRoundNameRequest,
        response: Response,
        aocs_service: AOCSService = Depends(getAOCSService),
        auth: HTTPAuthorizationCredentials = Depends(security),
    ):
        return await AOCSController.rename_round(
            response=response,
            round_id=round_id,
            round_name=payload.round_name,
            aocs_service=aocs_service,
            auth=auth,
        )

    @router.get("/api/aocs/config")
    async def get_aocs_config(
        response: Response,
        aocs_service: AOCSService = Depends(getAOCSService),
        auth: HTTPAuthorizationCredentials = Depends(security),
    ):
        return await AOCSController.get_config(
            response=response,
            aocs_service=aocs_service,
            auth=auth,
        )

    @router.put("/api/aocs/config")
    async def update_aocs_config(
        response: Response,
        payload: AOCSConfigRequestModel,
        aocs_service: AOCSService = Depends(getAOCSService),
        auth: HTTPAuthorizationCredentials = Depends(security),
    ):
        return await AOCSController.update_config(
            response=response,
            payload=payload,
            aocs_service=aocs_service,
            auth=auth,
        )
