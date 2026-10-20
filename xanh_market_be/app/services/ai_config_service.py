import uuid
from typing import Optional, List
from sqlalchemy.orm import Session

from app.core.exceptions import ResourceNotFoundException, ValidationException
from app.models.ai_core import AIModel, PromptTemplate
from app.repositories.ai_config_repo import AIModelRepository, PromptTemplateRepository
from app.schemas.ai_config_schema import (
    AIModelCreate,
    AIModelUpdate,
    PromptTemplateCreate,
    PromptTemplateUpdate,
)


class AIModelService:
    """Tầng xử lý logic nghiệp vụ cho Cấu hình Mô hình AI (AI Model)."""

    @classmethod
    def list_models(
        cls,
        db: Session,
        provider: Optional[str] = None,
        is_local: Optional[bool] = None,
    ) -> List[AIModel]:
        return AIModelRepository.list(db=db, provider=provider, is_local=is_local)

    @classmethod
    def get_model_by_id(cls, db: Session, model_id: uuid.UUID) -> AIModel:
        model = AIModelRepository.get_by_id(db=db, model_id=model_id)
        if not model:
            raise ResourceNotFoundException("Mô hình AI", model_id)
        return model

    @classmethod
    def create_model(cls, db: Session, model_in: AIModelCreate) -> AIModel:
        # Kiểm tra trùng lặp model_code
        existing = AIModelRepository.get_by_code(db=db, model_code=model_in.model_code)
        if existing:
            raise ValidationException(
                f"Mã mô hình '{model_in.model_code}' đã tồn tại trong registry"
            )
        return AIModelRepository.create(db=db, model_in=model_in)

    @classmethod
    def update_model(
        cls, db: Session, model_id: uuid.UUID, model_in: AIModelUpdate
    ) -> AIModel:
        model = cls.get_model_by_id(db=db, model_id=model_id)

        # Nếu đổi model_code, kiểm tra trùng lặp với model khác
        if model_in.model_code and model_in.model_code != model.model_code:
            existing = AIModelRepository.get_by_code(db=db, model_code=model_in.model_code)
            if existing and existing.id != model.id:
                raise ValidationException(
                    f"Mã mô hình '{model_in.model_code}' đã được đăng ký cho mô hình khác"
                )

        return AIModelRepository.update(db=db, db_model=model, model_in=model_in)

    @classmethod
    def delete_model(cls, db: Session, model_id: uuid.UUID) -> None:
        model = cls.get_model_by_id(db=db, model_id=model_id)
        AIModelRepository.delete(db=db, db_model=model)


class PromptTemplateService:
    """Tầng xử lý logic nghiệp vụ cho Mẫu câu lệnh (Prompt Template)."""

    @classmethod
    def list_templates(
        cls, db: Session, target_channel: Optional[str] = None
    ) -> List[PromptTemplate]:
        return PromptTemplateRepository.list(db=db, target_channel=target_channel)

    @classmethod
    def get_template_by_id(cls, db: Session, template_id: uuid.UUID) -> PromptTemplate:
        template = PromptTemplateRepository.get_by_id(db=db, template_id=template_id)
        if not template:
            raise ResourceNotFoundException("Mẫu câu lệnh (Prompt Template)", template_id)
        return template

    @classmethod
    def create_template(
        cls, db: Session, template_in: PromptTemplateCreate
    ) -> PromptTemplate:
        return PromptTemplateRepository.create(db=db, template_in=template_in)

    @classmethod
    def update_template(
        cls, db: Session, template_id: uuid.UUID, template_in: PromptTemplateUpdate
    ) -> PromptTemplate:
        template = cls.get_template_by_id(db=db, template_id=template_id)
        return PromptTemplateRepository.update(
            db=db, db_template=template, template_in=template_in
        )

    @classmethod
    def delete_template(cls, db: Session, template_id: uuid.UUID) -> None:
        template = cls.get_template_by_id(db=db, template_id=template_id)
        PromptTemplateRepository.delete(db=db, db_template=template)
