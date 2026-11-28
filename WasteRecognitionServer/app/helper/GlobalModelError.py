from fastapi import status
from fastapi.responses import JSONResponse

class InvalidGlobalModelParamError(Exception):
    pass

def handleGlobalModelErrors(app):
    @app.exception_handler(InvalidGlobalModelParamError)
    async def invalid_global_model_param_exception_handler(request, exc):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"message": "Invalid parameters for global model update."},
        )