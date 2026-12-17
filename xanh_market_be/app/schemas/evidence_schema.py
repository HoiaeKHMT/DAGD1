import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, AliasChoices


class EvidenceItemBase(BaseModel):
    batch_code: Optional[str] = Field(None, max_length=100, description="Mã lô/đợt thu hoạch liên kết")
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
        description="Dữ liệu cảm biến bổ trợ / cấu trúc JSON",
    )


class EvidenceItemCreate(EvidenceItemBase):
    pass


class EvidenceBatchCreate(BaseModel):
    evidences: List[EvidenceItemCreate] = Field(..., min_length=1, description="Danh sách các bằng chứng cần thêm mới hàng loạt")


class EvidenceItemUpdate(BaseModel):
    batch_code: Optional[str] = Field(None, max_length=100)
    evidence_type: Optional[str] = Field(None, max_length=50)
    recorded_at: Optional[datetime] = None
    title: Optional[str] = Field(None, max_length=255)
    content_text: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Dữ liệu cảm biến bổ trợ / cấu trúc JSON",
    )


class EvidenceItemResponse(EvidenceItemBase):
    id: uuid.UUID
    product_id: uuid.UUID
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        validation_alias=AliasChoices("metadata_", "metadata"),
        serialization_alias="metadata",
    )

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
