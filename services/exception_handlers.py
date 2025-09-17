from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from services.logging_service import logger
import traceback


def extract_user_id(request: Request):
    """Try to extract user identifier from the request body."""
    try:
        body = request.scope.get("body", {})
        return body.get("email", "unknown")
    except:
        return "unknown"


# Handles HTTPExceptions raised explicitly
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    user_id = extract_user_id(request)

    message = str(exc.detail) if isinstance(exc.detail, str) else str(exc.detail)

    logger.log(
        user_id=user_id,
        endpoint=f"{request.method} {request.url.path}",
        message=f"HTTPException: {message}",
        message_type="ERROR"
    )

    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": message}
    )


# Handles validation errors like missing required fields
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    user_id = extract_user_id(request)

    error_messages = "; ".join(
        [f"{err['loc'][-1]}: {err['msg']}" for err in exc.errors()]
    )

    logger.log(
        user_id=user_id,
        endpoint=f"{request.method} {request.url.path}",
        message=f"Validation error: {error_messages}",
        message_type="ERROR"
    )

    return JSONResponse(
        status_code=422,
        content={"detail": error_messages}
    )


# Handles all unexpected runtime errors
async def general_exception_handler(request: Request, exc: Exception):
    user_id = extract_user_id(request)

    full_trace = traceback.format_exc()

    logger.log(
        user_id=user_id,
        endpoint=f"{request.method} {request.url.path}",
        message=f"Unhandled Exception: {full_trace}",
        message_type="ERROR"
    )

    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )
