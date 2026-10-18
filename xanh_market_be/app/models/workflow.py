import uuid
from datetime import datetime
from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import String, DateTime, Text, Float, Integer, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.ai_core import GenerationRun


class ContentRevision(Base):
    __tablename__ = "content_revisions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("generation_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_no: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    edited_content: Mapped[str] = mapped_column(Text, nullable=False)
    edit_distance: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    edit_ratio: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    updated_by: Mapped[str] = mapped_column(String(100), default="system_ai", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    generation_run: Mapped["GenerationRun"] = relationship(back_populates="revisions")
    published_posts: Mapped[List["PublishedPost"]] = relationship(
        back_populates="revision", cascade="all, delete-orphan"
    )


class PublishedPost(Base):
    __tablename__ = "published_posts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    revision_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("content_revisions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    published_channel: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    external_post_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    published_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), nullable=False
    )

    # Relationships
    revision: Mapped["ContentRevision"] = relationship(back_populates="published_posts")
