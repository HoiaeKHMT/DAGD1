from datetime import datetime, timezone
from typing import Any, Generic, List, Optional, TypeVar, Union
from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class ErrorDetail(BaseModel):
    loc: Optional[List[Union[str, int]]] = None
    msg: str
    type: str


class ErrorInfo(BaseModel):
    code: str
    message: str
    details: Optional[List[Any]] = None


class APIResponse(BaseModel, Generic[T]):
    """Chuẩn hóa response đầu ra cho toàn bộ hệ thống API."""
    success: bool = True
    data: Optional[T] = None
    message: Optional[str] = "Thao tác thành công"
    error: Optional[ErrorInfo] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class PaginatedData(BaseModel, Generic[T]):
    """Cấu trúc dữ liệu phân trang."""
    total: int
    items: List[T]
    page: Optional[int] = 1
    limit: Optional[int] = 20

    model_config = ConfigDict(from_attributes=True)
