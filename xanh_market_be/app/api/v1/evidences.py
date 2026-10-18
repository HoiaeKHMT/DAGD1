import uuid
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ResourceNotFoundException
from app.repositories.farm_product_repo import ProductRepository
from app.repositories.evidence_repo import EvidenceRepository
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.evidence_schema import (
    EvidenceItemCreate,
    EvidenceItemResponse,
    EvidenceItemUpdate,
)

router = APIRouter(tags=["2. Evidence Items"])


@router.get(
    "/products/{product_id}/evidences",
    response_model=APIResponse[PaginatedData[EvidenceItemResponse]],
)
def list_product_evidences(
    product_id: uuid.UUID,
    evidence_type: Optional[str] = Query(None, description="Lọc theo loại: iot_sensor, harvest_event..."),
    from_date: Optional[datetime] = Query(None, description="Thời gian bắt đầu"),
    to_date: Optional[datetime] = Query(None, description="Thời gian kết thúc"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    product = ProductRepository.get_by_id(db, product_id)
    if not product:
        raise ResourceNotFoundException("Sản phẩm", product_id)

    skip = (page - 1) * limit
    items, total = EvidenceRepository.list_by_product(
        db=db,
        product_id=product_id,
        evidence_type=evidence_type,
        from_date=from_date,
        to_date=to_date,
        skip=skip,
        limit=limit,
    )
    data = PaginatedData[EvidenceItemResponse](
        total=total,
        items=[EvidenceItemResponse.model_validate(e) for e in items],
        page=page,
        limit=limit,
    )
    return APIResponse(data=data, message="Lấy danh sách bằng chứng thành công")


@router.post(
    "/products/{product_id}/evidences",
    response_model=APIResponse[EvidenceItemResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_evidence(
    product_id: uuid.UUID,
    evidence_in: EvidenceItemCreate,
    db: Session = Depends(get_db),
):
    product = ProductRepository.get_by_id(db, product_id)
    if not product:
        raise ResourceNotFoundException("Sản phẩm", product_id)

    evidence = EvidenceRepository.create(db=db, product_id=product_id, evidence_in=evidence_in)
    return APIResponse(
        data=EvidenceItemResponse.model_validate(evidence),
        message="Thêm bằng chứng mới thành công",
    )


@router.get("/evidences/{evidence_id}", response_model=APIResponse[EvidenceItemResponse])
def get_evidence(
    evidence_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    evidence = EvidenceRepository.get_by_id(db, evidence_id)
    if not evidence:
        raise ResourceNotFoundException("Bằng chứng nguồn", evidence_id)
    return APIResponse(data=EvidenceItemResponse.model_validate(evidence))


@router.put("/evidences/{evidence_id}", response_model=APIResponse[EvidenceItemResponse])
def update_evidence(
    evidence_id: uuid.UUID,
    evidence_in: EvidenceItemUpdate,
    db: Session = Depends(get_db),
):
    evidence = EvidenceRepository.get_by_id(db, evidence_id)
    if not evidence:
        raise ResourceNotFoundException("Bằng chứng nguồn", evidence_id)

    updated = EvidenceRepository.update(db=db, db_evidence=evidence, evidence_in=evidence_in)
    return APIResponse(
        data=EvidenceItemResponse.model_validate(updated),
        message="Cập nhật bằng chứng thành công",
    )


@router.delete("/evidences/{evidence_id}", response_model=APIResponse[dict])
def delete_evidence(
    evidence_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    evidence = EvidenceRepository.get_by_id(db, evidence_id)
    if not evidence:
        raise ResourceNotFoundException("Bằng chứng nguồn", evidence_id)

    EvidenceRepository.delete(db, evidence)
    return APIResponse(data={"id": str(evidence_id)}, message="Xóa bằng chứng thành công")
