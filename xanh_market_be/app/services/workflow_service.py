import uuid
from datetime import datetime, timezone
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session

from app.core.exceptions import AppException, ResourceNotFoundException
from app.repositories.generation_repo import GenerationRepository
from app.repositories.workflow_repo import WorkflowRepository
from app.utils.text_diff import (
    calculate_edit_distance,
    calculate_edit_ratio,
    generate_diff_html,
    generate_diff_text,
)
from app.schemas.workflow_schema import (
    ContentRevisionCreate,
    ContentRevisionResponse,
    RevisionDiffResponse,
    ApprovalActionRequest,
    ApprovalActionResponse,
    PublishPostCreate,
    PublishedPostResponse,
)


class WorkflowService:
    """Tầng Business Logic phục vụ Quản lý hiệu đính (Human-in-the-loop), Phê duyệt và Xuất bản."""

    @classmethod
    def create_revision(
        cls,
        db: Session,
        run_id: uuid.UUID,
        rev_in: ContentRevisionCreate,
    ) -> ContentRevisionResponse:
        run = GenerationRepository.get_run_by_id(db, run_id)
        if not run:
            raise ResourceNotFoundException("Lượt sinh nội dung (Generation Run)", run_id)

        latest = WorkflowRepository.get_latest_revision(db, run_id)
        next_version = (latest.version_no + 1) if latest else 2

        # QUY ƯỚC NGHIÊN CỨU: Luôn so sánh trực tiếp với generated_text gốc của AI (version 1)
        # để đo lường chính xác Human Editing Effort thực tế
        edit_dist = calculate_edit_distance(run.generated_text, rev_in.edited_content)
        edit_rat = calculate_edit_ratio(run.generated_text, rev_in.edited_content)

        db_rev = WorkflowRepository.create_revision(
            db=db,
            run_id=run.id,
            version_no=next_version,
            edited_content=rev_in.edited_content,
            edit_distance=edit_dist,
            edit_ratio=edit_rat,
            updated_by=rev_in.updated_by,
        )

        # Tự động cập nhật trạng thái vòng đời bài viết sang IN_REVIEW
        # Nếu bài đang ở DRAFT, APPROVED hay REJECTED mà có biên tập mới thì đều phải duyệt lại
        if run.status != "IN_REVIEW":
            GenerationRepository.update_status(db, run, "IN_REVIEW")

        return ContentRevisionResponse(
            id=db_rev.id,
            run_id=db_rev.run_id,
            version_no=db_rev.version_no,
            edited_content=db_rev.edited_content,
            edit_distance=db_rev.edit_distance,
            edit_ratio=db_rev.edit_ratio,
            updated_by=db_rev.updated_by,
            updated_at=db_rev.updated_at,
            run_status=run.status,
        )

    @classmethod
    def compare_revisions(
        cls,
        db: Session,
        revision_id: uuid.UUID,
        compare_with_id: uuid.UUID,
    ) -> RevisionDiffResponse:
        rev_from = WorkflowRepository.get_revision_by_id(db, compare_with_id)
        if not rev_from:
            raise ResourceNotFoundException("Phiên bản gốc so sánh", compare_with_id)

        rev_to = WorkflowRepository.get_revision_by_id(db, revision_id)
        if not rev_to:
            raise ResourceNotFoundException("Phiên bản đích so sánh", revision_id)

        dist = calculate_edit_distance(rev_from.edited_content, rev_to.edited_content)
        ratio = calculate_edit_ratio(rev_from.edited_content, rev_to.edited_content)
        diff_txt = generate_diff_text(rev_from.edited_content, rev_to.edited_content)
        diff_htm = generate_diff_html(rev_from.edited_content, rev_to.edited_content)

        return RevisionDiffResponse(
            from_revision_id=rev_from.id,
            to_revision_id=rev_to.id,
            diff_html=diff_htm,
            diff_text=diff_txt,
            edit_distance=dist,
            edit_ratio=ratio,
        )

    @classmethod
    def update_approval_status(
        cls,
        db: Session,
        run_id: uuid.UUID,
        req: ApprovalActionRequest,
    ) -> ApprovalActionResponse:
        run = GenerationRepository.get_run_by_id(db, run_id)
        if not run:
            raise ResourceNotFoundException("Lượt sinh nội dung (Generation Run)", run_id)

        updated_run = GenerationRepository.update_status(
            db=db,
            db_run=run,
            new_status=req.status,
            reviewer=req.reviewer,
            review_notes=req.review_notes,
        )
        return ApprovalActionResponse(
            run_id=updated_run.id,
            status=updated_run.status,
            reviewer=updated_run.reviewer,
            review_notes=updated_run.review_notes,
            updated_at=datetime.now(timezone.utc),
        )

    @classmethod
    def publish_revision(
        cls,
        db: Session,
        revision_id: uuid.UUID,
        publish_in: PublishPostCreate,
    ) -> PublishedPostResponse:
        revision = WorkflowRepository.get_revision_by_id(db, revision_id)
        if not revision:
            raise ResourceNotFoundException("Phiên bản chỉnh sửa (Revision)", revision_id)

        run = revision.generation_run
        # Kiểm tra điều kiện duyệt bài (cho phép xuất bản nhiều lần lên nhiều kênh nếu đã APPROVED hoặc PUBLISHED)
        if run.status not in ("APPROVED", "PUBLISHED"):
            raise AppException(
                status_code=400,
                code="INVALID_POST_STATUS",
                message=f"Bài viết hiện ở trạng thái '{run.status}'. Phải được duyệt (APPROVED) trước khi xuất bản.",
            )

        db_post = WorkflowRepository.create_published_post(
            db=db,
            revision_id=revision.id,
            published_channel=publish_in.published_channel,
            external_post_url=publish_in.external_post_url,
        )

        # Cập nhật run.status sang PUBLISHED
        GenerationRepository.update_status(db, run, "PUBLISHED")

        return PublishedPostResponse(
            id=db_post.id,
            revision_id=db_post.revision_id,
            run_id=run.id,
            published_channel=db_post.published_channel,
            external_post_url=db_post.external_post_url,
            published_at=db_post.published_at,
            run_status="PUBLISHED",
        )

    @classmethod
    def list_revisions_by_run(
        cls, db: Session, run_id: uuid.UUID
    ) -> List[ContentRevisionResponse]:
        run = GenerationRepository.get_run_by_id(db, run_id)
        if not run:
            raise ResourceNotFoundException("Lượt sinh nội dung (Generation Run)", run_id)

        revisions = WorkflowRepository.get_revisions_by_run(db, run_id)
        return [ContentRevisionResponse.model_validate(r) for r in revisions]

    @classmethod
    def list_published_posts(
        cls,
        db: Session,
        channel: Optional[str] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        page: int = 1,
        limit: int = 20,
    ) -> Tuple[List[PublishedPostResponse], int]:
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
        return resp_items, total
