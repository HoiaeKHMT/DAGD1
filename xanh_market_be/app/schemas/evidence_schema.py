import uuid
from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, ConfigDict, Field, AliasChoices


class EvidenceItemBase(BaseModel):
    evidence_type: str = Field(
        ...,
        max_length=50,
        description="Loại bằng chứng: cultivation_diary, iot_sensor, harvest_event, quality_cert, image_meta",
    )
    recorded_at: datetime = Field(..., description="Thời gian ghi nhận bằng chứng")
    title: str = Field(..., max_length=255, description="Tiêu đề tóm tắt bằng chứng")
    content_text: str = Field(..., description="Nội dung chi tiết của bằng chứng")
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        validation_alias=AliasChoices("metadata_", "metadata"),
        serialization_alias="metadata",
        description="Dữ liệu cảm biến bổ trợ / cấu trúc JSON",
    )


class EvidenceItemCreate(EvidenceItemBase):
    product_id: Optional[uuid.UUID] = Field(None, description="ID của sản phẩm (nếu không lấy từ path URL)")


class EvidenceItemUpdate(BaseModel):
    evidence_type: Optional[str] = Field(None, max_length=50)
    recorded_at: Optional[datetime] = None
    title: Optional[str] = Field(None, max_length=255)
    content_text: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        validation_alias=AliasChoices("metadata_", "metadata"),
        serialization_alias="metadata",
    )


class EvidenceItemResponse(EvidenceItemBase):
    id: uuid.UUID
    product_id: uuid.UUID

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
