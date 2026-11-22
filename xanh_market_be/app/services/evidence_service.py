import uuid
from datetime import datetime
from typing import Optional, Tuple, List
from sqlalchemy.orm import Session

from app.core.exceptions import ResourceNotFoundException, ValidationException
from app.models.farm_product import EvidenceItem
from app.repositories.evidence_repo import EvidenceRepository
from app.repositories.farm_product_repo import ProductRepository
from app.schemas.evidence_schema import EvidenceItemCreate, EvidenceItemUpdate


class EvidenceService:
    """Tầng xử lý logic nghiệp vụ cho Bằng chứng nguồn nông sản (Evidence Item)."""

    @classmethod
    def list_by_product(
        cls,
        db: Session,
        product_id: uuid.UUID,
        evidence_type: Optional[str] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        page: int = 1,
        limit: int = 20,
    ) -> Tuple[List[EvidenceItem], int]:
        # Xác thực sản phẩm tồn tại
        product = ProductRepository.get_by_id(db, product_id)
        if not product:
            raise ResourceNotFoundException("Sản phẩm", product_id)

        skip = (page - 1) * limit
        return EvidenceRepository.list_by_product(
            db=db,
            product_id=product_id,
            evidence_type=evidence_type,
            from_date=from_date,
            to_date=to_date,
            skip=skip,
            limit=limit,
        )

    @classmethod
    def get_evidence_by_id(cls, db: Session, evidence_id: uuid.UUID) -> EvidenceItem:
        evidence = EvidenceRepository.get_by_id(db=db, evidence_id=evidence_id)
        if not evidence:
            raise ResourceNotFoundException("Bằng chứng nguồn (Evidence)", evidence_id)
        return evidence

    @classmethod
    def create_evidence(
        cls, db: Session, product_id: uuid.UUID, evidence_in: EvidenceItemCreate
    ) -> EvidenceItem:
        product = ProductRepository.get_by_id(db, product_id)
        if not product:
            raise ResourceNotFoundException("Sản phẩm", product_id)

        return EvidenceRepository.create(db=db, product_id=product_id, evidence_in=evidence_in)

    @classmethod
    def create_batch(
        cls, db: Session, product_id: uuid.UUID, evidences_in: List[EvidenceItemCreate]
    ) -> List[EvidenceItem]:
        product = ProductRepository.get_by_id(db, product_id)
        if not product:
            raise ResourceNotFoundException("Sản phẩm", product_id)

        if not evidences_in:
            raise ValidationException("Danh sách bằng chứng tải lên không được rỗng")

        return EvidenceRepository.create_batch(db=db, product_id=product_id, evidences_in=evidences_in)

    # Alias tương thích ngược
    batch_create_evidences = create_batch

    @classmethod
    def update_evidence(
        cls, db: Session, evidence_id: uuid.UUID, evidence_in: EvidenceItemUpdate
    ) -> EvidenceItem:
        evidence = cls.get_evidence_by_id(db=db, evidence_id=evidence_id)
        return EvidenceRepository.update(db=db, db_evidence=evidence, evidence_in=evidence_in)

    @classmethod
    def delete_evidence(cls, db: Session, evidence_id: uuid.UUID) -> None:
        evidence = cls.get_evidence_by_id(db=db, evidence_id=evidence_id)
        EvidenceRepository.delete(db=db, db_evidence=evidence)
