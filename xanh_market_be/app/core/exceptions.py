from typing import Any, List, Optional
from fastapi import HTTPException, status


class AppException(HTTPException):
    """Lớp Exception cơ sở cho các lỗi nghiệp vụ của hệ thống (khớp chuẩn API_SPECIFICATION.md)."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: Optional[List[Any]] = None,
    ):
        super().__init__(
            status_code=status_code,
            detail={
                "code": code,
                "message": message,
                "details": details or [],
            },
        )
        self.code = code
        self.error_code = code  # Alias để hỗ trợ tương thích ngược
        self.message = message
        self.details = details or []


class ValidationException(AppException):
    def __init__(self, message: str = "Dữ liệu đầu vào không hợp lệ", details: Optional[List[Any]] = None):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="VALIDATION_ERROR",
            message=message,
            details=details,
        )


class UnauthorizedException(AppException):
    def __init__(self, message: str = "Token xác thực hết hạn hoặc không hợp lệ"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="UNAUTHORIZED",
            message=message,
        )


class ForbiddenException(AppException):
    def __init__(self, message: str = "Không có quyền thao tác trên tài nguyên này"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            code="PERMISSION_DENIED",
            message=message,
        )


class ResourceNotFoundException(AppException):
    def __init__(self, resource_name: str, resource_id: Any):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            code="RESOURCE_NOT_FOUND",
            message=f"Không tìm thấy {resource_name} với mã {resource_id}",
        )


class ModelInvocationException(AppException):
    def __init__(self, message: str = "Mô hình LLM không phản hồi hoặc gặp lỗi runtime", details: Optional[List[Any]] = None):
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            code="MODEL_INVOCATION_FAILED",
            message=message,
            details=details,
        )


class InvalidEvidenceSelectionException(AppException):
    def __init__(self, message: str = "Bằng chứng được chọn không hợp lệ hoặc không thuộc về sản phẩm này"):
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            code="INVALID_EVIDENCE_SELECTION",
            message=message,
        )


class InternalServerException(AppException):
    def __init__(self, message: str = "Lỗi máy chủ chưa được kiểm soát", details: Optional[List[Any]] = None):
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="INTERNAL_SERVER_ERROR",
            message=message,
            details=details,
        )
