import uuid
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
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
    revisions = WorkflowService.list_revisions_by_run(db=db, run_id=run_id)
    return APIResponse(data=revisions, message="Lấy danh sách các phiên bản chỉnh sửa thành công")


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
    diff_result = WorkflowService.compare_revisions(
        db=db,
        revision_id=revision_id,
        compare_with_id=compare_with,
    )
    return APIResponse(data=diff_result, message="Tính toán độ lệch văn bản thành công")


# ================= MODULE 7: APPROVAL & PUBLISHING =================
@router.patch(
    "/generation-runs/{run_id}/status",
    response_model=APIResponse[ApprovalActionResponse],
)
@router.post(
    "/generation-runs/{run_id}/approval",
    response_model=APIResponse[ApprovalActionResponse],
    include_in_schema=False,
)
def approve_or_reject_run(
    run_id: uuid.UUID,
    action_in: ApprovalActionRequest,
    db: Session = Depends(get_db),
):
    result = WorkflowService.update_approval_status(
        db=db,
        run_id=run_id,
        req=action_in,
    )
    msg = "Phê duyệt bài viết thành công" if action_in.status == "APPROVED" else f"Cập nhật trạng thái sang {action_in.status} thành công"
    return APIResponse(data=result, message=msg)


@router.post(
    "/revisions/{revision_id}/publish",
    response_model=APIResponse[PublishedPostResponse],
    status_code=status.HTTP_201_CREATED,
)
def publish_post(
    revision_id: uuid.UUID,
    publish_in: PublishPostCreate,
    db: Session = Depends(get_db),
):
    post = WorkflowService.publish_revision(
        db=db,
        revision_id=revision_id,
        publish_in=publish_in,
    )
    return APIResponse(data=post, message="Xuất bản bài viết lên kênh thành công")


@router.get("/published-posts", response_model=APIResponse[PaginatedData[PublishedPostResponse]])
def list_published_posts(
    channel: Optional[str] = Query(None, description="Lọc theo kênh: facebook_fanpage, website_cms..."),
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    items, total = WorkflowService.list_published_posts(
        db=db,
        channel=channel,
        from_date=from_date,
        to_date=to_date,
        page=page,
        limit=limit,
    )
    data = PaginatedData[PublishedPostResponse](
        total=total,
        items=items,
        page=page,
        limit=limit,
    )
    return APIResponse(data=data, message="Lấy danh sách bài viết đã xuất bản thành công")
