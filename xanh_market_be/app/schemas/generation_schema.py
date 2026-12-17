import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class GenerationRunParams(BaseModel):
    temperature: Optional[float] = Field(0.4, ge=0.0, le=2.0)
    top_p: Optional[float] = Field(0.9, ge=0.0, le=1.0)
    max_tokens: Optional[int] = Field(2048, ge=50, le=8192)


class GenerationRunCreate(BaseModel):
    product_id: uuid.UUID = Field(..., description="ID của sản phẩm cần sinh nội dung")
    model_id: uuid.UUID = Field(..., description="ID của mô hình AI sẽ thực thi")
    template_id: uuid.UUID = Field(..., description="ID của prompt template áp dụng")
    evidence_ids: List[uuid.UUID] = Field(..., min_length=1, description="Danh sách ID các bằng chứng được lựa chọn")
    parameters: Optional[GenerationRunParams] = Field(default_factory=GenerationRunParams)


class BatchCompareCreate(BaseModel):
    product_id: uuid.UUID = Field(..., description="ID của sản phẩm cần sinh nội dung")
    model_ids: List[uuid.UUID] = Field(..., min_length=2, description="Danh sách các mô hình cần đối sánh song song")
    template_id: uuid.UUID = Field(..., description="ID của prompt template áp dụng")
    evidence_ids: List[uuid.UUID] = Field(..., min_length=1, description="Danh sách ID các bằng chứng được lựa chọn")
    parameters: Optional[GenerationRunParams] = Field(default_factory=GenerationRunParams)


class GroundedClaimItem(BaseModel):
    claim: str = Field(..., description="Mệnh đề được trích xuất từ bài viết")
    evidence_id: Optional[uuid.UUID] = Field(None, description="ID của bằng chứng nguồn hỗ trợ cho mệnh đề")
    is_verified: bool = Field(True, description="Mệnh đề có được chứng thực bởi bằng chứng hay không")
    confidence: float = Field(1.0, ge=0.0, le=1.0, description="Độ tin cậy của thuật toán factuality check")
    verification_label: Optional[str] = Field(
        "SUPPORTED",
        description="Nhãn kiểm chứng theo Báo cáo: SUPPORTED, CONTRADICTED, INSUFFICIENT_EVIDENCE, NON_VERIFIABLE",
    )


class RunEvidenceItem(BaseModel):
    evidence_id: uuid.UUID
    is_cited: bool = True

    model_config = ConfigDict(from_attributes=True)


class GenerationRunResponse(BaseModel):
    run_id: uuid.UUID
    product_id: uuid.UUID
    model_id: uuid.UUID
    template_id: uuid.UUID
    parameters: Optional[Dict[str, Any]] = None
    compiled_prompt: str
    generated_text: str
    grounded_claims: Optional[List[GroundedClaimItem]] = None
    factuality_score: Optional[float] = None
    latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    estimated_cost: Decimal
    reviewer: Optional[str] = None
    review_notes: Optional[str] = None
    status: str
    created_at: datetime
    evidences: Optional[List[RunEvidenceItem]] = None
    initial_revision_id: Optional[uuid.UUID] = None

    model_config = ConfigDict(from_attributes=True)


class BatchCompareItemResponse(BaseModel):
    run_id: uuid.UUID
    model_id: uuid.UUID
    model_code: str
    is_local: bool
    latency_ms: float
    factuality_score: Optional[float] = None
    estimated_cost: Decimal
    status: str
    generated_text: str

    model_config = ConfigDict(from_attributes=True)


class BatchCompareResponse(BaseModel):
    batch_id: str
    total_models: int
    runs: List[BatchCompareItemResponse]

    model_config = ConfigDict(from_attributes=True)
