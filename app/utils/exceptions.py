from fastapi import HTTPException, status
from app.schemas.common import ErrorResponse, ErrorDetail

class AppException(HTTPException):
    """Custom application exception"""
    
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        details: dict = None
    ):
        super().__init__(
            status_code=status_code,
            detail=ErrorResponse(
                error=ErrorDetail(
                    code=code,
                    message=message,
                    details=details or {}
                )
            ).dict()
        )

class ValidationError(AppException):
    """Validation error"""
    def __init__(self, message: str = "Validation failed", details: dict = None):
        super().__init__(
            code="VALIDATION_ERROR",
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details=details
        )

class NotFoundError(AppException):
    """Resource not found error"""
    def __init__(self, resource: str = "Resource", details: dict = None):
        super().__init__(
            code="NOT_FOUND",
            message=f"{resource} not found",
            status_code=status.HTTP_404_NOT_FOUND,
            details=details
        )

class UnauthorizedError(AppException):
    """Unauthorized error"""
    def __init__(self, message: str = "Unauthorized", details: dict = None):
        super().__init__(
            code="UNAUTHORIZED",
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            details=details
        )

class ForbiddenError(AppException):
    """Forbidden error"""
    def __init__(self, message: str = "Forbidden", details: dict = None):
        super().__init__(
            code="FORBIDDEN",
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
            details=details
        )

class ConflictError(AppException):
    """Conflict error"""
    def __init__(self, message: str = "Resource conflict", details: dict = None):
        super().__init__(
            code="CONFLICT",
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            details=details
        )