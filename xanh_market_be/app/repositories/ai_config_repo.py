import uuid
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ai_core import AIModel, PromptTemplate
from app.schemas.ai_config_schema import (
    AIModelCreate,
    AIModelUpdate,
    PromptTemplateCreate,
    PromptTemplateUpdate,
)


class AIModelRepository:
    """Tầng Data Access cho Entity AIModel (Module 3)."""

    @staticmethod
    def get_by_id(db: Session, model_id: uuid.UUID) -> Optional[AIModel]:
        stmt = select(AIModel).where(AIModel.id == model_id)
        return db.scalar(stmt)

    @staticmethod
    def get_by_code(db: Session, model_code: str) -> Optional[AIModel]:
        stmt = select(AIModel).where(AIModel.model_code == model_code)
        return db.scalar(stmt)

    @staticmethod
    def list(
        db: Session,
        is_local: Optional[bool] = None,
        provider: Optional[str] = None,
    ) -> List[AIModel]:
        stmt = select(AIModel)
        if is_local is not None:
            stmt = stmt.where(AIModel.is_local == is_local)
        if provider:
            stmt = stmt.where(AIModel.provider.ilike(provider))
        stmt = stmt.order_by(AIModel.model_code.asc())
        return list(db.scalars(stmt).all())

    @staticmethod
    def create(db: Session, model_in: AIModelCreate) -> AIModel:
        db_model = AIModel(
            model_code=model_in.model_code,
            provider=model_in.provider,
            is_local=model_in.is_local,
            input_cost_per_1m=model_in.input_cost_per_1m,
            output_cost_per_1m=model_in.output_cost_per_1m,
        )
        db.add(db_model)
        db.commit()
        db.refresh(db_model)
        return db_model

    @staticmethod
    def update(db: Session, db_model: AIModel, model_in: AIModelUpdate) -> AIModel:
        update_data = model_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_model, field, value)
        db.commit()
        db.refresh(db_model)
        return db_model

    @staticmethod
    def delete(db: Session, db_model: AIModel) -> bool:
        db.delete(db_model)
        db.commit()
        return True


class PromptTemplateRepository:
    """Tầng Data Access cho Entity PromptTemplate (Module 4)."""

    @staticmethod
    def get_by_id(db: Session, template_id: uuid.UUID) -> Optional[PromptTemplate]:
        stmt = select(PromptTemplate).where(PromptTemplate.id == template_id)
        return db.scalar(stmt)

    @staticmethod
    def list(db: Session, target_channel: Optional[str] = None) -> List[PromptTemplate]:
        stmt = select(PromptTemplate)
        if target_channel:
            stmt = stmt.where(PromptTemplate.target_channel == target_channel)
        stmt = stmt.order_by(PromptTemplate.title.asc())
        return list(db.scalars(stmt).all())

    @staticmethod
    def create(db: Session, template_in: PromptTemplateCreate) -> PromptTemplate:
        db_template = PromptTemplate(
            title=template_in.title,
            version=template_in.version,
            target_channel=template_in.target_channel,
            system_prompt=template_in.system_prompt,
            prompt_template=template_in.prompt_template,
        )
        db.add(db_template)
        db.commit()
        db.refresh(db_template)
        return db_template

    @staticmethod
    def update(db: Session, db_template: PromptTemplate, template_in: PromptTemplateUpdate) -> PromptTemplate:
        update_data = template_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_template, field, value)
        db.commit()
        db.refresh(db_template)
        return db_template

    @staticmethod
    def delete(db: Session, db_template: PromptTemplate) -> bool:
        db.delete(db_template)
        db.commit()
        return True
