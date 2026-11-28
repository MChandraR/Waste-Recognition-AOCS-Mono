from fastapi import HTTPException, status
from fastapi.responses import JSONResponse

class InvalidTokenError(Exception):
    pass  

class NoTokenProvidedError(Exception):
    pass

class NotPermittedError(Exception):
    pass

def handleAuthErrors(app):
    @app.exception_handler(InvalidTokenError)
    async def invalid_token_exception_handler(request, exc):
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"status" : 401 ,"message": "Invalid or expired authentication token."},
        )
    
    @app.exception_handler(NoTokenProvidedError)
    async def no_token_provided_exception_handler(request, exc):
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"status" : 401 ,"message": "No authentication token provided."},
        )
    

    @app.exception_handler(NotPermittedError)
    async def handle_not_permitted_request_error(request, exc):
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"status" : status.HTTP_403_FORBIDDEN ,"message": "Forbidden : You dont have access to ths endpoint or method.", "data" : None},
        )