"""
Standardized API error models and global exception handlers.
"""
from datetime import datetime, timezone
from typing import Any, List, Optional

from fastapi import Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class ApiError(BaseModel):
    status: int
    error: str
    message: str
    path: str
    timestamp: str
    details: Optional[List[Any]] = None

async def http_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handles generic HTTP exceptions."""
    status_code = getattr(exc, "status_code", status.HTTP_500_INTERNAL_SERVER_ERROR)
    detail = getattr(exc, "detail", str(exc))

    error = ApiError(
        status=status_code,
        error="HttpError",
        message=str(detail),
        path=request.url.path,
        timestamp=datetime.now(timezone.utc).isoformat(),
        details=[]
    )
    return JSONResponse(status_code=status_code, content=error.model_dump())

async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handles Pydantic validation failures."""
    status_code = getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422)
    error = ApiError(
        status=status_code,
        error="ValidationError",
        message="Request validation failed.",
        path=request.url.path,
        timestamp=datetime.now(timezone.utc).isoformat(),
        details=jsonable_encoder(exc.errors()),
    )
    return JSONResponse(status_code=status_code, content=error.model_dump())
