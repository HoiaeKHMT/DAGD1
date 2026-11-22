import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


# ================= CONTENT REVISION SCHEMAS =================
class ContentRevisionCreate(BaseModel):
    edited_content: str = Field(..., description="Nội dung bài viết sau khi Operator biên tập lại")
    updated_by: str = Field("operator", max_length=100, description="Tên định danh người chỉnh sửa")

    @field_validator("edited_content")
    @classmethod
    def validate_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Nội dung biên tập không được để trống hoặc chỉ chứa khoảng trắng")
        return v


class ContentRevisionResponse(BaseModel):
    id: uuid.UUID
    run_id: uuid.UUID
    version_no: int
    edited_content: str
    edit_distance: int
    edit_ratio: float
    updated_by: str
    updated_at: datetime
    run_status: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class RevisionDiffResponse(BaseModel):
    from_revision_id: uuid.UUID
    to_revision_id: uuid.UUID
    diff_html: Optional[str] = Field(None, description="HTML diff hiển thị visual trên giao diện")
    diff_text: Optional[str] = Field(None, description="Line-by-line diff text")
    edit_distance: int
    edit_ratio: float


# ================= APPROVAL FLOW SCHEMAS =================
class ApprovalActionRequest(BaseModel):
    status: str = Field(..., pattern="^(APPROVED|REJECTED|IN_REVIEW)$", description="Trạng thái phê duyệt mới")
    reviewer: str = Field(..., max_length=100, description="Tên người duyệt (Trưởng nhóm / Reviewer)")
    review_notes: Optional[str] = Field(None, description="Ghi chú đánh giá / Lý do phê duyệt hoặc từ chối")


class ApprovalActionResponse(BaseModel):
    run_id: uuid.UUID
    status: str
    reviewer: Optional[str] = None
    review_notes: Optional[str] = None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ================= PUBLISHED POST SCHEMAS =================
class PublishPostCreate(BaseModel):
    published_channel: str = Field(..., max_length=50, description="Kênh xuất bản: facebook_fanpage, website_cms, zalo_oa...")
    external_post_url: Optional[str] = Field(None, max_length=1000, description="Đường link bài viết thực tế sau khi đăng tải")


class PublishedPostResponse(BaseModel):
    id: uuid.UUID
    revision_id: uuid.UUID
    run_id: Optional[uuid.UUID] = None
    published_channel: str
    external_post_url: Optional[str] = None
    published_at: datetime
    run_status: Optional[str] = "PUBLISHED"

    model_config = ConfigDict(from_attributes=True)
