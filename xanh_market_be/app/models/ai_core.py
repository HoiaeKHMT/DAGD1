import uuid
from datetime import datetime
from decimal import Decimal
from typing import List, Optional, Any, TYPE_CHECKING
from sqlalchemy import String, Numeric, DateTime, Text, Float, Integer, Boolean, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.farm_product import Product, EvidenceItem
    from app.models.workflow import ContentRevision


class PromptTemplate(Base):
    __tablename__ = "prompt_templates"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    version: Mapped[str] = mapped_column(String(20), default="1.0.0", nullable=False)
    target_channel: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_template: Mapped[str] = mapped_column(Text, nullable=False)

    # Relationships
    generation_runs: Mapped[List["GenerationRun"]] = relationship(
        back_populates="template"
    )


class AIModel(Base):
    __tablename__ = "ai_models"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    model_code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    is_local: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    input_cost_per_1m: Mapped[Decimal] = mapped_column(Numeric(10, 4), default=0.0, nullable=False)
    output_cost_per_1m: Mapped[Decimal] = mapped_column(Numeric(10, 4), default=0.0, nullable=False)

    # Relationships
    generation_runs: Mapped[List["GenerationRun"]] = relationship(
        back_populates="model"
    )


class GenerationRun(Base):
    __tablename__ = "generation_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ai_models.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    template_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("prompt_templates.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    parameters: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    compiled_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    generated_text: Mapped[str] = mapped_column(Text, nullable=False)
    grounded_claims: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    factuality_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_cost: Mapped[Decimal] = mapped_column(Numeric(10, 6), default=0.0, nullable=False)
    reviewer: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    review_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="DRAFT", nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False, index=True
    )

    # Relationships
    product: Mapped["Product"] = relationship(back_populates="generation_runs")
    model: Mapped["AIModel"] = relationship(back_populates="generation_runs")
    template: Mapped["PromptTemplate"] = relationship(back_populates="generation_runs")
    run_evidences: Mapped[List["RunEvidence"]] = relationship(
        back_populates="generation_run", cascade="all, delete-orphan"
    )
    revisions: Mapped[List["ContentRevision"]] = relationship(
        back_populates="generation_run", cascade="all, delete-orphan"
    )


class RunEvidence(Base):
    __tablename__ = "run_evidences"

    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("generation_runs.id", ondelete="CASCADE"), primary_key=True
    )
    evidence_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("evidence_items.id", ondelete="CASCADE"), primary_key=True
    )
    is_cited: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    generation_run: Mapped["GenerationRun"] = relationship(back_populates="run_evidences")
    evidence_item: Mapped["EvidenceItem"] = relationship(back_populates="run_evidences")
