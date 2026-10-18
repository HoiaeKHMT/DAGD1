import uuid
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ResourceNotFoundException
from app.repositories.workflow_repo import WorkflowRepository
from app.services.workflow_service import WorkflowService
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.workflow_schema import (
    ApprovalActionRequest,
    ApprovalActionResponse,
    ContentRevisionCreate,
    ContentRevisionResponse,
    PublishPostCreate,
    PublishedPostResponse,
    RevisionDiffResponse,
)

router = APIRouter(tags=["6 & 7. Revisions, Approval & Publishing"])


# ================= MODULE 6: CONTENT REVISIONS =================
@router.get(
    "/generation-runs/{run_id}/revisions",
    response_model=APIResponse[List[ContentRevisionResponse]],
)
def list_revisions(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    revisions = WorkflowRepository.get_revisions_by_run(db, run_id)
    data = [ContentRevisionResponse.model_validate(r) for r in revisions]
    return APIResponse(data=data, message="Lấy danh sách các phiên bản chỉnh sửa thành công")


@router.post(
    "/generation-runs/{run_id}/revisions",
    response_model=APIResponse[ContentRevisionResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_revision(
    run_id: uuid.UUID,
    rev_in: ContentRevisionCreate,
    db: Session = Depends(get_db),
):
    result = WorkflowService.create_revision(db=db, run_id=run_id, rev_in=rev_in)
    return APIResponse(
        data=result,
        message="Lưu bản chỉnh sửa mới thành công, trạng thái chuyển sang IN_REVIEW",
    )


@router.get("/revisions/{revision_id}/diff", response_model=APIResponse[RevisionDiffResponse])
def compare_revisions(
    revision_id: uuid.UUID,
    compare_with: uuid.UUID = Query(..., description="ID của phiên bản cần so sánh cùng"),
    db: Session = Depends(get_db),
):
    result = WorkflowService.compare_revisions(
        db=db,
        revision_id=revision_id,
        compare_with_id=compare_with,
    )
    return APIResponse(data=result, message="Tạo diff thành công")


@router.patch("/generation-runs/{run_id}/status", response_model=APIResponse[ApprovalActionResponse])
def update_approval_status(
    run_id: uuid.UUID,
    req: ApprovalActionRequest,
    db: Session = Depends(get_db),
):
    result = WorkflowService.update_approval_status(db=db, run_id=run_id, req=req)
    msg = "Nội dung bài viết đã được phê duyệt" if req.status == "APPROVED" else f"Cập nhật trạng thái sang {req.status}"
    return APIResponse(data=result, message=msg)


# ================= MODULE 7: PUBLISHED POSTS =================
@router.post(
    "/revisions/{revision_id}/publish",
    response_model=APIResponse[PublishedPostResponse],
    status_code=status.HTTP_201_CREATED,
)
def publish_revision(
    revision_id: uuid.UUID,
    publish_in: PublishPostCreate,
    db: Session = Depends(get_db),
):
    result = WorkflowService.publish_revision(db=db, revision_id=revision_id, publish_in=publish_in)
    return APIResponse(data=result, message="Xuất bản bài viết thành công")


@router.get("/published-posts", response_model=APIResponse[PaginatedData[PublishedPostResponse]])
def list_published_posts(
    channel: Optional[str] = Query(None, description="Lọc theo kênh: facebook_fanpage, website_cms..."),
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * limit
    items, total = WorkflowRepository.list_published_posts(
        db=db,
        channel=channel,
        from_date=from_date,
        to_date=to_date,
        skip=skip,
        limit=limit,
    )

    resp_items = []
    for p in items:
        resp_items.append(
            PublishedPostResponse(
                id=p.id,
                revision_id=p.revision_id,
                run_id=p.revision.run_id if p.revision else None,
                published_channel=p.published_channel,
                external_post_url=p.external_post_url,
                published_at=p.published_at,
                run_status="PUBLISHED",
            )
        )

    data = PaginatedData[PublishedPostResponse](
        total=total,
        items=resp_items,
        page=page,
        limit=limit,
    )
    return APIResponse(data=data, message="Lấy danh sách bài viết đã xuất bản thành công")
