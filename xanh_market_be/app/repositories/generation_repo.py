import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.ai_core import GenerationRun, RunEvidence
from app.models.workflow import ContentRevision


class GenerationRepository:
    """Tầng Data Access cho GenerationRun và RunEvidence (Module 5)."""

    @staticmethod
    def get_run_by_id(db: Session, run_id: uuid.UUID) -> Optional[GenerationRun]:
        stmt = (
            select(GenerationRun)
            .options(
                selectinload(GenerationRun.run_evidences),
                selectinload(GenerationRun.revisions),
                selectinload(GenerationRun.model),
                selectinload(GenerationRun.template),
                selectinload(GenerationRun.product),
            )
            .where(GenerationRun.id == run_id)
        )
        return db.scalar(stmt)

    @staticmethod
    def list_runs(
        db: Session,
        product_id: Optional[uuid.UUID] = None,
        model_id: Optional[uuid.UUID] = None,
        status: Optional[str] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[List[GenerationRun], int]:
        stmt = select(GenerationRun)

        if product_id:
            stmt = stmt.where(GenerationRun.product_id == product_id)
        if model_id:
            stmt = stmt.where(GenerationRun.model_id == model_id)
        if status:
            stmt = stmt.where(GenerationRun.status == status)
        if from_date:
            stmt = stmt.where(GenerationRun.created_at >= from_date)
        if to_date:
            stmt = stmt.where(GenerationRun.created_at <= to_date)

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = db.scalar(count_stmt) or 0

        items_stmt = (
            stmt.options(
                selectinload(GenerationRun.run_evidences),
                selectinload(GenerationRun.revisions),
            )
            .order_by(GenerationRun.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        items = list(db.scalars(items_stmt).all())
        return items, total

    @staticmethod
    def create_run_with_relations(
        db: Session,
        run_data: Dict[str, Any],
        evidence_ids: List[uuid.UUID],
        citation_map: Optional[Dict[Any, bool]] = None,
    ) -> GenerationRun:
        """
        Tạo mới GenerationRun, tự động gắn RunEvidences và khởi tạo ContentRevision v1.
        Đảm bảo tính toàn vẹn trong 1 Transaction.
        """
        db_run = GenerationRun(**run_data)
        db.add(db_run)
        db.flush()  # Sinh ID cho db_run

        # 1. Thêm danh sách RunEvidence liên kết với trạng thái trích dẫn thực tế
        for eid in set(evidence_ids):
            is_cited = True
            if citation_map is not None:
                # Kiểm tra cả key dạng UUID và dạng chuỗi
                is_cited = citation_map.get(eid, citation_map.get(str(eid), False))

            run_evi = RunEvidence(
                run_id=db_run.id,
                evidence_id=eid,
                is_cited=is_cited,
            )
            db.add(run_evi)

        # 2. Tự động khởi tạo phiên bản đầu tiên ContentRevision v1 (bản gốc do AI sinh)
        initial_revision = ContentRevision(
            run_id=db_run.id,
            version_no=1,
            edited_content=db_run.generated_text,
            edit_distance=0,
            edit_ratio=0.0,
            updated_by="system_ai",
        )
        db.add(initial_revision)

        db.commit()
        db.refresh(db_run)
        return db_run

    @staticmethod
    def update_status(
        db: Session,
        db_run: GenerationRun,
        new_status: str,
        reviewer: Optional[str] = None,
        review_notes: Optional[str] = None,
    ) -> GenerationRun:
        db_run.status = new_status
        if reviewer is not None:
            db_run.reviewer = reviewer
        if review_notes is not None:
            db_run.review_notes = review_notes
        db.commit()
        db.refresh(db_run)
        return db_run

    @staticmethod
    def update_run(db: Session, db_run: GenerationRun, update_data: Dict[str, Any]) -> GenerationRun:
        for field, value in update_data.items():
            setattr(db_run, field, value)
        db.commit()
        db.refresh(db_run)
        return db_run

    @staticmethod
    def get_run_evidences(db: Session, run_id: uuid.UUID) -> List[RunEvidence]:
        stmt = select(RunEvidence).where(RunEvidence.run_id == run_id)
        return list(db.scalars(stmt).all())
