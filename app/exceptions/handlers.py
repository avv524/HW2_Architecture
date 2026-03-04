from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.exceptions.errors import BusinessException, ErrorCode


def business_exception_handler(request: Request, exc: BusinessException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error_code": exc.error_code.value,
            "message": exc.message,
            "details": exc.details,
        },
    )


def validation_exception_handler(request: Request, exc: RequestValidationError):
    violations = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"] if loc != "body")
        violations.append({"field": field, "message": error["msg"]})

    return JSONResponse(
        status_code=400,
        content={
            "error_code": ErrorCode.VALIDATION_ERROR.value,
            "message": "Validation failed",
            "details": {"violations": violations},
        },
    )