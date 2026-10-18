import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ResourceNotFoundException, ValidationException
from app.repositories.ai_config_repo import AIModelRepository
from app.schemas.common import APIResponse
from app.schemas.ai_config_schema import AIModelCreate, AIModelResponse, AIModelUpdate

router = APIRouter(prefix="/ai-models", tags=["3. AI Models"])


@router.get("", response_model=APIResponse[List[AIModelResponse]])
def list_ai_models(
    is_local: Optional[bool] = Query(None, description="Lọc theo local (Ollama) hoặc cloud"),
    provider: Optional[str] = Query(None, description="Lọc theo nhà cung cấp: openai, ollama, google"),
    db: Session = Depends(get_db),
):
    models = AIModelRepository.list(db=db, is_local=is_local, provider=provider)
    data = [AIModelResponse.model_validate(m) for m in models]
    return APIResponse(data=data, message="Lấy danh sách mô hình AI thành công")


@router.post("", response_model=APIResponse[AIModelResponse], status_code=status.HTTP_201_CREATED)
def create_ai_model(
    model_in: AIModelCreate,
    db: Session = Depends(get_db),
):
    existing = AIModelRepository.get_by_code(db, model_in.model_code)
    if existing:
        raise ValidationException(f"Mã mô hình '{model_in.model_code}' đã tồn tại trong registry")

    model = AIModelRepository.create(db=db, model_in=model_in)
    return APIResponse(
        data=AIModelResponse.model_validate(model),
        message="Thêm mô hình AI mới thành công",
    )


@router.get("/{model_id}", response_model=APIResponse[AIModelResponse])
def get_ai_model(
    model_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    model = AIModelRepository.get_by_id(db=db, model_id=model_id)
    if not model:
        raise ResourceNotFoundException("Mô hình AI", model_id)
    return APIResponse(data=AIModelResponse.model_validate(model))


@router.put("/{model_id}", response_model=APIResponse[AIModelResponse])
def update_ai_model(
    model_id: uuid.UUID,
    model_in: AIModelUpdate,
    db: Session = Depends(get_db),
):
    model = AIModelRepository.get_by_id(db=db, model_id=model_id)
    if not model:
        raise ResourceNotFoundException("Mô hình AI", model_id)

    if model_in.model_code and model_in.model_code != model.model_code:
        existing = AIModelRepository.get_by_code(db, model_in.model_code)
        if existing:
            raise ValidationException(f"Mã mô hình '{model_in.model_code}' đã được đăng ký")

    updated = AIModelRepository.update(db=db, db_model=model, model_in=model_in)
    return APIResponse(
        data=AIModelResponse.model_validate(updated),
        message="Cập nhật mô hình AI thành công",
    )


@router.delete("/{model_id}", response_model=APIResponse[dict])
def delete_ai_model(
    model_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    model = AIModelRepository.get_by_id(db=db, model_id=model_id)
    if not model:
        raise ResourceNotFoundException("Mô hình AI", model_id)

    AIModelRepository.delete(db=db, db_model=model)
    return APIResponse(data={"id": str(model_id)}, message="Xóa mô hình AI thành công")
