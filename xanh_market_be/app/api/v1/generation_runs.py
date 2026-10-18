import uuid
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ResourceNotFoundException
from app.repositories.generation_repo import GenerationRepository
from app.services.generation_service import GenerationService
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.generation_schema import (
    BatchCompareCreate,
    BatchCompareResponse,
    GenerationRunCreate,
    GenerationRunResponse,
    GroundedClaimItem,
    RunEvidenceItem,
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
    run = GenerationRepository.get_run_by_id(db=db, run_id=run_id)
    if not run:
        raise ResourceNotFoundException("Lượt sinh nội dung", run_id)

    claims_resp = []
    if run.grounded_claims and isinstance(run.grounded_claims, list):
        for c in run.grounded_claims:
            claims_resp.append(
                GroundedClaimItem(
                    claim=c.get("claim", ""),
                    evidence_id=c.get("evidence_id"),
                    is_verified=c.get("is_verified", True),
                    confidence=c.get("confidence", 1.0),
                )
            )

    evidences_resp = [
        RunEvidenceItem(evidence_id=re.evidence_id, is_cited=re.is_cited)
        for re in run.run_evidences
    ]
    initial_rev_id = run.revisions[0].id if run.revisions else None

    run_resp = GenerationRunResponse(
        run_id=run.id,
        product_id=run.product_id,
        model_id=run.model_id,
        template_id=run.template_id,
        compiled_prompt=run.compiled_prompt,
        generated_text=run.generated_text,
        grounded_claims=claims_resp,
        factuality_score=run.factuality_score,
        latency_ms=run.latency_ms,
        prompt_tokens=run.prompt_tokens,
        completion_tokens=run.completion_tokens,
        estimated_cost=run.estimated_cost,
        status=run.status,
        created_at=run.created_at,
        evidences=evidences_resp,
        initial_revision_id=initial_rev_id,
    )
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
    skip = (page - 1) * limit
    items, total = GenerationRepository.list_runs(
        db=db,
        product_id=product_id,
        model_id=model_id,
        status=status,
        from_date=from_date,
        to_date=to_date,
        skip=skip,
        limit=limit,
    )

    resp_items = []
    for run in items:
        evidences_resp = [
            RunEvidenceItem(evidence_id=re.evidence_id, is_cited=re.is_cited)
            for re in run.run_evidences
        ]
        resp_items.append(
            GenerationRunResponse(
                run_id=run.id,
                product_id=run.product_id,
                model_id=run.model_id,
                template_id=run.template_id,
                compiled_prompt=run.compiled_prompt,
                generated_text=run.generated_text,
                grounded_claims=[],
                factuality_score=run.factuality_score,
                latency_ms=run.latency_ms,
                prompt_tokens=run.prompt_tokens,
                completion_tokens=run.completion_tokens,
                estimated_cost=run.estimated_cost,
                status=run.status,
                created_at=run.created_at,
                evidences=evidences_resp,
                initial_revision_id=run.revisions[0].id if run.revisions else None,
            )
        )

    data = PaginatedData[GenerationRunResponse](
        total=total,
        items=resp_items,
        page=page,
        limit=limit,
    )
    return APIResponse(data=data, message="Lấy lịch sử sinh nội dung thành công")
