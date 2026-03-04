from enum import Enum
from http import HTTPStatus


class ErrorCode(str, Enum):
    PRODUCT_NOT_FOUND       = "PRODUCT_NOT_FOUND"
    PRODUCT_INACTIVE        = "PRODUCT_INACTIVE"
    ORDER_NOT_FOUND         = "ORDER_NOT_FOUND"
    ORDER_LIMIT_EXCEEDED    = "ORDER_LIMIT_EXCEEDED"
    ORDER_HAS_ACTIVE        = "ORDER_HAS_ACTIVE"
    INVALID_STATE_TRANSITION = "INVALID_STATE_TRANSITION"
    INSUFFICIENT_STOCK      = "INSUFFICIENT_STOCK"
    PROMO_CODE_INVALID      = "PROMO_CODE_INVALID"
    PROMO_CODE_MIN_AMOUNT   = "PROMO_CODE_MIN_AMOUNT"
    ORDER_OWNERSHIP_VIOLATION = "ORDER_OWNERSHIP_VIOLATION"
    VALIDATION_ERROR        = "VALIDATION_ERROR"
    ACCESS_DENIED           = "ACCESS_DENIED"
    TOKEN_EXPIRED           = "TOKEN_EXPIRED"
    TOKEN_INVALID           = "TOKEN_INVALID"
    REFRESH_TOKEN_INVALID   = "REFRESH_TOKEN_INVALID"


ERROR_STATUS_MAP: dict[ErrorCode, int] = {
    ErrorCode.PRODUCT_NOT_FOUND:        404,
    ErrorCode.PRODUCT_INACTIVE:         409,
    ErrorCode.ORDER_NOT_FOUND:          404,
    ErrorCode.ORDER_LIMIT_EXCEEDED:     429,
    ErrorCode.ORDER_HAS_ACTIVE:         409,
    ErrorCode.INVALID_STATE_TRANSITION: 409,
    ErrorCode.INSUFFICIENT_STOCK:       409,
    ErrorCode.PROMO_CODE_INVALID:       422,
    ErrorCode.PROMO_CODE_MIN_AMOUNT:    422,
    ErrorCode.ORDER_OWNERSHIP_VIOLATION: 403,
    ErrorCode.VALIDATION_ERROR:         400,
    ErrorCode.ACCESS_DENIED:            403,
    ErrorCode.TOKEN_EXPIRED:            401,
    ErrorCode.TOKEN_INVALID:            401,
    ErrorCode.REFRESH_TOKEN_INVALID:    401,
}


class BusinessException(Exception):
    def __init__(self, error_code: ErrorCode, message: str, details: dict | None = None):
        self.error_code = error_code
        self.message = message
        self.details = details
        self.status_code = ERROR_STATUS_MAP[error_code]