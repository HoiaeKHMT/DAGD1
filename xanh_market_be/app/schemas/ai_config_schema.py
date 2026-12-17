import uuid
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


# ================= AI MODEL SCHEMAS =================
class AIModelBase(BaseModel):
    model_code: str = Field(..., max_length=100, description="Mã định danh mô hình: qwen2.5:7b, openai/gpt-oss-120b, gemini-3.5-flash-lite...")
    provider: str = Field(..., max_length=50, description="Nhà cung cấp: ollama, groq, google, vllm...")
    is_local: bool = Field(False, description="Mô hình chạy local tự host hay qua Cloud API")
    input_cost_per_1m: Decimal = Field(Decimal("0.00"), ge=0, description="Chi phí 1 triệu input tokens (USD)")
    output_cost_per_1m: Decimal = Field(Decimal("0.00"), ge=0, description="Chi phí 1 triệu output tokens (USD)")


class AIModelCreate(AIModelBase):
    pass


class AIModelUpdate(BaseModel):
    model_code: Optional[str] = Field(None, max_length=100)
    provider: Optional[str] = Field(None, max_length=50)
    is_local: Optional[bool] = None
    input_cost_per_1m: Optional[Decimal] = Field(None, ge=0)
    output_cost_per_1m: Optional[Decimal] = Field(None, ge=0)


class AIModelResponse(AIModelBase):
    id: uuid.UUID

    model_config = ConfigDict(from_attributes=True)


# ================= PROMPT TEMPLATE SCHEMAS =================
class PromptTemplateBase(BaseModel):
    title: str = Field(..., max_length=255, description="Tiêu đề mẫu prompt")
    version: str = Field("1.0.0", max_length=20, description="Phiên bản mẫu prompt (VD: 1.0.0)")
    target_channel: str = Field(..., max_length=50, description="Kênh tiếp thị: facebook, tiktok_script, website...")
    system_prompt: str = Field(..., description="Chỉ dẫn hệ thống, quy định tone of voice và ràng buộc bằng chứng")
    prompt_template: str = Field(..., description="Template chứa biến thay thế: {{product_name}}, {{evidence_list}}...")


class PromptTemplateCreate(PromptTemplateBase):
    pass


class PromptTemplateUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    version: Optional[str] = Field(None, max_length=20)
    target_channel: Optional[str] = Field(None, max_length=50)
    system_prompt: Optional[str] = None
    prompt_template: Optional[str] = None


class PromptTemplateResponse(PromptTemplateBase):
    id: uuid.UUID

    model_config = ConfigDict(from_attributes=True)
