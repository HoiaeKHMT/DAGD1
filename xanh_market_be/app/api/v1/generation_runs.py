import uuid
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.generation_service import GenerationService
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.generation_schema import (
    BatchCompareCreate,
    BatchCompareResponse,
    GenerationRunCreate,
    GenerationRunResponse,
)

router = APIRouter(prefix="/generation-runs", tags=["5. Generation Runs"])


@router.post("", response_model=APIResponse[GenerationRunResponse], status_code=status.HTTP_201_CREATED)
def run_generation(
    req: GenerationRunCreate,
    db: Session = Depends(get_db),
):
    result = GenerationService.execute_generation_run(db=db, req=req)
    return APIResponse(data=result, message="Khởi tạo và sinh nội dung AI thành công")


@router.post("/batch-compare", response_model=APIResponse[BatchCompareResponse], status_code=status.HTTP_201_CREATED)
def run_batch_compare(
    req: BatchCompareCreate,
    db: Session = Depends(get_db),
):
    result = GenerationService.execute_batch_compare(db=db, req=req)
    return APIResponse(data=result, message="Thực thi đối sánh đa mô hình thành công")


@router.get("/{run_id}", response_model=APIResponse[GenerationRunResponse])
def get_generation_run(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    run_resp = GenerationService.get_run_detail(db=db, run_id=run_id)
    return APIResponse(data=run_resp)


@router.get("", response_model=APIResponse[PaginatedData[GenerationRunResponse]])
def list_generation_runs(
    product_id: Optional[uuid.UUID] = Query(None),
    model_id: Optional[uuid.UUID] = Query(None),
    status: Optional[str] = Query(None, description="DRAFT, IN_REVIEW, APPROVED, REJECTED, PUBLISHED, FAILED"),
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    items, total = GenerationService.list_runs_paginated(
        db=db,
        product_id=product_id,
        model_id=model_id,
        status=status,
        from_date=from_date,
        to_date=to_date,
        page=page,
        limit=limit,
    )
    data = PaginatedData[GenerationRunResponse](
        total=total,
        items=items,
        page=page,
        limit=limit,
    )
    return APIResponse(data=data, message="Lấy lịch sử sinh nội dung thành công")
