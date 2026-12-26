from typing import Optional
from fastapi import Response, status
from fastapi.security import HTTPAuthorizationCredentials

from app.core.auth import verify_jwt_access_token
from app.models.api_request.AOCSNormRequestModel import (
    AOCSConfigRequestModel,
    AOCSNormRequestModel,
    AOCSSelectRequestModel,
)
from app.models.api_response.AOCSResponseModel import (
    AOCSClientStatusResponse,
    AOCSConfigResponse,
    AOCSNormSubmitResponse,
    AOCSRoundSummaryResponse,
)
from app.models.api_response.ResponseBody import ResponseBody
from app.services.AOCSService import AOCSService
from app.services.GlobalModelInfoService import GlobalModelInfoService
from app.services.UserService import UserService


class AOCSController:
    @staticmethod
    async def submit_norm(
        response: Response,
        payload: AOCSNormRequestModel,
        aocs_service: AOCSService,
        user_service: UserService,
        global_model_info_service: GlobalModelInfoService,
        auth: HTTPAuthorizationCredentials = None,
    ):
        user_auth = verify_jwt_access_token(auth)
        status_code, message, data = await aocs_service.submit_client_norm(
            user_id=user_auth["user_id"],
            payload=payload,
            user_service=user_service,
            global_model_info_service=global_model_info_service,
        )
        response.status_code = status_code
        return ResponseBody[AOCSNormSubmitResponse](
            status=status_code,
            message=message,
            data=AOCSNormSubmitResponse(**data) if data else None,
        )

    @staticmethod
    async def get_client_status(
        response: Response,
        aocs_service: AOCSService,
        user_service: UserService,
        auth: HTTPAuthorizationCredentials = None,
    ):
        user_auth = verify_jwt_access_token(auth)
        data = await aocs_service.get_client_status(
            user_id=user_auth["user_id"],
            user_service=user_service,
        )
        response.status_code = status.HTTP_200_OK
        return ResponseBody[AOCSClientStatusResponse](
            status=response.status_code,
            message="Berhasil mendapatkan status AOCS client.",
            data=AOCSClientStatusResponse(**data),
        )

    @staticmethod
    async def trigger_selection(
        response: Response,
        aocs_service: AOCSService,
        payload: AOCSSelectRequestModel = None,
        auth: HTTPAuthorizationCredentials = None,
    ):
        verify_jwt_access_token(auth, adminonly=True)
        seed = payload.seed if payload else None
        expected_batch_size = payload.expected_batch_size if payload else None
        status_code, message, data = await aocs_service.trigger_sampling_for_active_round(
            seed=seed, expected_batch_size=expected_batch_size
        )
        response.status_code = status_code
        return ResponseBody[AOCSRoundSummaryResponse](
            status=status_code,
            message=message,
            data=AOCSRoundSummaryResponse(**data) if data else None,
        )

    @staticmethod
    async def get_current_round(
        response: Response,
        aocs_service: AOCSService,
        auth: HTTPAuthorizationCredentials = None,
        include_archive: bool = False,
    ):
        verify_jwt_access_token(auth)
        summary = aocs_service.get_current_round_summary(include_archive=include_archive)
        if not summary:
            response.status_code = status.HTTP_404_NOT_FOUND
            return ResponseBody[AOCSRoundSummaryResponse](
                status=response.status_code,
                message="Belum ada round AOCS yang tercatat.",
                data=None,
            )
        response.status_code = status.HTTP_200_OK
        return ResponseBody[AOCSRoundSummaryResponse](
            status=response.status_code,
            message="Berhasil mendapatkan ringkasan round AOCS.",
            data=AOCSRoundSummaryResponse(**summary),
        )

    @staticmethod
    async def reset_rounds(
        response: Response,
        aocs_service: AOCSService,
        s3_service=None,
        global_model=None,
        global_model_info_service: GlobalModelInfoService = None,
        auth: HTTPAuthorizationCredentials = None,
    ):
        import asyncio

        verify_jwt_access_token(auth, adminonly=True)
        result = aocs_service.reset_rounds(s3_service=s3_service)

        if global_model_info_service is not None:
            default_info = GlobalModelInfoService.build_default_model_info()
            await global_model_info_service.updateModelInfo(default_info)

        if global_model is not None:
            reload_info = await asyncio.to_thread(global_model.reload_model)
            await global_model.saveClassifierParams()
            result["model_reload"] = reload_info

        response.status_code = status.HTTP_200_OK
        return ResponseBody[dict](
            status=response.status_code,
            message="Berhasil mereset round AOCS, mengarsipkan data lama, dan memuat ulang base model.",
            data=result,
        )

    @staticmethod
    async def remove_participant(
        response: Response,
        user_id: str,
        aocs_service: AOCSService,
        round_id: Optional[str] = None,
        auth: HTTPAuthorizationCredentials = None,
    ):
        verify_jwt_access_token(auth, adminonly=True)
        status_code, message, data = aocs_service.remove_participant_from_round(
            user_id=user_id,
            round_id=round_id,
        )
        response.status_code = status_code
        return ResponseBody[AOCSRoundSummaryResponse](
            status=status_code,
            message=message,
            data=AOCSRoundSummaryResponse(**data) if data else None,
        )

    @staticmethod
    async def list_rounds(
        response: Response,
        aocs_service: AOCSService,
        search: Optional[str] = None,
        limit: int = 50,
        auth: HTTPAuthorizationCredentials = None,
    ):
        verify_jwt_access_token(auth, adminonly=False)
        rounds = await aocs_service.list_rounds(search=search, limit=limit)
        response.status_code = status.HTTP_200_OK
        return {
            "status": 200,
            "count": len(rounds),
            "data": rounds,
        }

    @staticmethod
    async def get_round_details(
        response: Response,
        round_id: str,
        aocs_service: AOCSService,
        auth: HTTPAuthorizationCredentials = None,
    ):
        verify_jwt_access_token(auth, adminonly=False)
        details = await aocs_service.get_round_details(round_id)
        if not details:
            response.status_code = status.HTTP_404_NOT_FOUND
            return {"status": 404, "message": f"Round '{round_id}' not found"}
        response.status_code = status.HTTP_200_OK
        return {"status": 200, "data": details}

    @staticmethod
    async def rename_round(
        response: Response,
        round_id: str,
        round_name: str,
        aocs_service: AOCSService,
        auth: HTTPAuthorizationCredentials = None,
    ):
        verify_jwt_access_token(auth, adminonly=True)
        try:
            updated = await aocs_service.rename_round(round_id, round_name)
        except ValueError as exc:
            response.status_code = status.HTTP_400_BAD_REQUEST
            return {"status": 400, "message": str(exc)}
        if not updated:
            response.status_code = status.HTTP_404_NOT_FOUND
            return {"status": 404, "message": f"Round '{round_id}' not found"}
        response.status_code = status.HTTP_200_OK
        return {"status": 200, "message": "Round name updated", "data": updated}

    @staticmethod
    async def get_config(
        response: Response,
        aocs_service: AOCSService,
        auth: HTTPAuthorizationCredentials = None,
    ):
        verify_jwt_access_token(auth)
        config = aocs_service.get_config()
        response.status_code = status.HTTP_200_OK
        return ResponseBody[AOCSConfigResponse](
            status=response.status_code,
            message="Berhasil mendapatkan konfigurasi AOCS.",
            data=AOCSConfigResponse(**config),
        )

    @staticmethod
    async def update_config(
        response: Response,
        payload: AOCSConfigRequestModel,
        aocs_service: AOCSService,
        auth: HTTPAuthorizationCredentials = None,
    ):
        verify_jwt_access_token(auth, adminonly=True)
        updated = aocs_service.update_config(payload)
        response.status_code = status.HTTP_200_OK
        return ResponseBody[AOCSConfigResponse](
            status=response.status_code,
            message="Berhasil memperbarui konfigurasi AOCS.",
            data=AOCSConfigResponse(**updated),
        )
