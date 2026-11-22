import uuid
from datetime import datetime
from typing import List, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.farm_product import EvidenceItem
from app.schemas.evidence_schema import EvidenceItemCreate, EvidenceItemUpdate


class EvidenceRepository:
    """Tầng Data Access cho Entity EvidenceItem (Module 2)."""

    @staticmethod
    def get_by_id(db: Session, evidence_id: uuid.UUID) -> Optional[EvidenceItem]:
        stmt = select(EvidenceItem).where(EvidenceItem.id == evidence_id)
        return db.scalar(stmt)

    @staticmethod
    def get_by_ids(db: Session, evidence_ids: List[uuid.UUID]) -> List[EvidenceItem]:
        """Lấy danh sách bằng chứng theo danh sách UUID phục vụ việc biên soạn prompt."""
        if not evidence_ids:
            return []
        stmt = select(EvidenceItem).where(EvidenceItem.id.in_(evidence_ids))
        return list(db.scalars(stmt).all())

    @staticmethod
    def list_by_product(
        db: Session,
        product_id: uuid.UUID,
        evidence_type: Optional[str] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[List[EvidenceItem], int]:
        stmt = select(EvidenceItem).where(EvidenceItem.product_id == product_id)

        if evidence_type:
            stmt = stmt.where(EvidenceItem.evidence_type == evidence_type)
        if from_date:
            stmt = stmt.where(EvidenceItem.recorded_at >= from_date)
        if to_date:
            stmt = stmt.where(EvidenceItem.recorded_at <= to_date)

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = db.scalar(count_stmt) or 0

        items_stmt = stmt.order_by(EvidenceItem.recorded_at.desc()).offset(skip).limit(limit)
        items = list(db.scalars(items_stmt).all())
        return items, total

    @staticmethod
    def create(db: Session, product_id: uuid.UUID, evidence_in: EvidenceItemCreate) -> EvidenceItem:
        db_evidence = EvidenceItem(
            product_id=product_id,
            batch_code=evidence_in.batch_code,
            evidence_type=evidence_in.evidence_type,
            recorded_at=evidence_in.recorded_at,
            title=evidence_in.title,
            content_text=evidence_in.content_text,
            metadata_=evidence_in.metadata,
        )
        db.add(db_evidence)
        db.commit()
        db.refresh(db_evidence)
        return db_evidence

    @staticmethod
    def create_batch(
        db: Session, product_id: uuid.UUID, evidences_in: List[EvidenceItemCreate]
    ) -> List[EvidenceItem]:
        created_items = []
        for item_in in evidences_in:
            db_item = EvidenceItem(
                product_id=product_id,
                batch_code=item_in.batch_code,
                evidence_type=item_in.evidence_type,
                recorded_at=item_in.recorded_at,
                title=item_in.title,
                content_text=item_in.content_text,
                metadata_=item_in.metadata,
            )
            db.add(db_item)
            created_items.append(db_item)
        db.commit()
        for item in created_items:
            db.refresh(item)
        return created_items

    @staticmethod
    def update(db: Session, db_evidence: EvidenceItem, evidence_in: EvidenceItemUpdate) -> EvidenceItem:
        update_data = evidence_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if field == "metadata":
                db_evidence.metadata_ = value
            else:
                setattr(db_evidence, field, value)
        db.commit()
        db.refresh(db_evidence)
        return db_evidence

    @staticmethod
    def delete(db: Session, db_evidence: EvidenceItem) -> bool:
        db.delete(db_evidence)
        db.commit()
        return True
