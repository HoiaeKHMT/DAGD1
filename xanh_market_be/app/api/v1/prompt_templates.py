import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.common import APIResponse
from app.schemas.ai_config_schema import (
    PromptTemplateCreate,
    PromptTemplateResponse,
    PromptTemplateUpdate,
)
from app.services.ai_config_service import PromptTemplateService

router = APIRouter(prefix="/prompt-templates", tags=["4. Prompt Templates"])


@router.get("", response_model=APIResponse[List[PromptTemplateResponse]])
def list_prompt_templates(
    target_channel: Optional[str] = Query(None, description="Lọc theo kênh: facebook, website, tiktok_script..."),
    db: Session = Depends(get_db),
):
    templates = PromptTemplateService.list_templates(db=db, target_channel=target_channel)
    data = [PromptTemplateResponse.model_validate(t) for t in templates]
    return APIResponse(data=data, message="Lấy danh sách prompt template thành công")


@router.post("", response_model=APIResponse[PromptTemplateResponse], status_code=status.HTTP_201_CREATED)
def create_prompt_template(
    template_in: PromptTemplateCreate,
    db: Session = Depends(get_db),
):
    template = PromptTemplateService.create_template(db=db, template_in=template_in)
    return APIResponse(
        data=PromptTemplateResponse.model_validate(template),
        message="Thêm mẫu prompt thành công",
    )


@router.get("/{template_id}", response_model=APIResponse[PromptTemplateResponse])
def get_prompt_template(
    template_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    template = PromptTemplateService.get_template_by_id(db=db, template_id=template_id)
    return APIResponse(data=PromptTemplateResponse.model_validate(template))


@router.put("/{template_id}", response_model=APIResponse[PromptTemplateResponse])
def update_prompt_template(
    template_id: uuid.UUID,
    template_in: PromptTemplateUpdate,
    db: Session = Depends(get_db),
):
    updated = PromptTemplateService.update_template(
        db=db, template_id=template_id, template_in=template_in
    )
    return APIResponse(
        data=PromptTemplateResponse.model_validate(updated),
        message="Cập nhật mẫu prompt thành công",
    )


@router.delete("/{template_id}", response_model=APIResponse[dict])
def delete_prompt_template(
    template_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    PromptTemplateService.delete_template(db=db, template_id=template_id)
    return APIResponse(data={"id": str(template_id)}, message="Xóa mẫu prompt thành công")
