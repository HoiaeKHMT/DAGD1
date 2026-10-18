import uuid
from datetime import datetime
from typing import List, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.workflow import ContentRevision, PublishedPost


class WorkflowRepository:
    """Tầng Data Access cho ContentRevision (Module 6) và PublishedPost (Module 7)."""

    # ================= REVISIONS =================
    @staticmethod
    def get_revisions_by_run(db: Session, run_id: uuid.UUID) -> List[ContentRevision]:
        stmt = (
            select(ContentRevision)
            .where(ContentRevision.run_id == run_id)
            .order_by(ContentRevision.version_no.asc())
        )
        return list(db.scalars(stmt).all())

    @staticmethod
    def get_revision_by_id(db: Session, revision_id: uuid.UUID) -> Optional[ContentRevision]:
        stmt = (
            select(ContentRevision)
            .options(selectinload(ContentRevision.generation_run))
            .where(ContentRevision.id == revision_id)
        )
        return db.scalar(stmt)

    @staticmethod
    def get_latest_revision(db: Session, run_id: uuid.UUID) -> Optional[ContentRevision]:
        stmt = (
            select(ContentRevision)
            .where(ContentRevision.run_id == run_id)
            .order_by(ContentRevision.version_no.desc())
            .limit(1)
        )
        return db.scalar(stmt)

    @staticmethod
    def create_revision(
        db: Session,
        run_id: uuid.UUID,
        version_no: int,
        edited_content: str,
        edit_distance: int,
        edit_ratio: float,
        updated_by: str,
    ) -> ContentRevision:
        db_revision = ContentRevision(
            run_id=run_id,
            version_no=version_no,
            edited_content=edited_content,
            edit_distance=edit_distance,
            edit_ratio=edit_ratio,
            updated_by=updated_by,
        )
        db.add(db_revision)
        db.commit()
        db.refresh(db_revision)
        return db_revision

    # ================= PUBLISHED POSTS =================
    @staticmethod
    def create_published_post(
        db: Session,
        revision_id: uuid.UUID,
        published_channel: str,
        external_post_url: Optional[str] = None,
    ) -> PublishedPost:
        db_post = PublishedPost(
            revision_id=revision_id,
            published_channel=published_channel,
            external_post_url=external_post_url,
        )
        db.add(db_post)
        db.commit()
        db.refresh(db_post)
        return db_post

    @staticmethod
    def get_published_post_by_id(db: Session, post_id: uuid.UUID) -> Optional[PublishedPost]:
        stmt = (
            select(PublishedPost)
            .options(
                selectinload(PublishedPost.revision).selectinload(ContentRevision.generation_run)
            )
            .where(PublishedPost.id == post_id)
        )
        return db.scalar(stmt)

    @staticmethod
    def list_published_posts(
        db: Session,
        channel: Optional[str] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[List[PublishedPost], int]:
        stmt = select(PublishedPost)

        if channel:
            stmt = stmt.where(PublishedPost.published_channel == channel)
        if from_date:
            stmt = stmt.where(PublishedPost.published_at >= from_date)
        if to_date:
            stmt = stmt.where(PublishedPost.published_at <= to_date)

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = db.scalar(count_stmt) or 0

        items_stmt = (
            stmt.options(
                selectinload(PublishedPost.revision).selectinload(ContentRevision.generation_run)
            )
            .order_by(PublishedPost.published_at.desc())
            .offset(skip)
            .limit(limit)
        )
        items = list(db.scalars(items_stmt).all())
        return items, total
