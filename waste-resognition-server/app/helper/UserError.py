from fastapi import HTTPException, status
from fastapi.responses import JSONResponse

class UserNotFoundError(Exception):
    pass   

class InvalidCredentialsError(Exception):
    pass

class UserAlreadyExistsError(Exception):
    pass


def handleUserErrors(app):
    @app.exception_handler(UserNotFoundError)
    async def user_not_found_exception_handler(request, exc):
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"message": "User not found."},
        )

    @app.exception_handler(InvalidCredentialsError)
    async def invalid_credentials_exception_handler(request, exc):
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"status" : "failed" ,"message": "Invalid username or password."},
        )

    @app.exception_handler(UserAlreadyExistsError)
    async def user_already_exists_exception_handler(request, exc):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"message": "User already exists."},
        )

