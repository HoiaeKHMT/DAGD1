import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.ai_core import AIModel, GenerationRun, PromptTemplate
from app.models.workflow import ContentRevision


class AnalyticsRepository:
    """Tầng Data Access phục vụ Đánh giá khoa học & Đối sánh Benchmark (Module 8)."""

    @staticmethod
    def get_model_benchmarks(
        db: Session,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        channel: Optional[str] = None,
        product_id: Optional[uuid.UUID] = None,
    ) -> List[Dict[str, Any]]:
        """
        Thống kê tổng hợp theo tiêu chí: Quality (Factuality) x Latency x Cost x Edit Burden
        cho từng mô hình AI trong khoảng thời gian chỉ định.
        """
        # Subquery tìm revision cuối cùng (phiên bản cao nhất) của mỗi Run
        latest_rev_subquery = (
            select(
                ContentRevision.run_id,
                func.max(ContentRevision.version_no).label("max_version"),
            )
            .group_by(ContentRevision.run_id)
            .subquery()
        )

        # Join ContentRevision để lấy đúng edit_distance và edit_ratio của bản cuối cùng
        latest_revision = (
            select(
                ContentRevision.run_id,
                ContentRevision.edit_distance,
                ContentRevision.edit_ratio,
            )
            .join(
                latest_rev_subquery,
                (ContentRevision.run_id == latest_rev_subquery.c.run_id)
                & (ContentRevision.version_no == latest_rev_subquery.c.max_version),
            )
            .subquery()
        )

        # Query thống kê chính gom nhóm theo AIModel
        stmt = (
            select(
                AIModel.id.label("model_id"),
                AIModel.model_code,
                AIModel.provider,
                AIModel.is_local,
                func.count(GenerationRun.id).label("total_runs"),
                func.coalesce(func.avg(GenerationRun.latency_ms), 0.0).label("avg_latency_ms"),
                func.avg(GenerationRun.factuality_score).label("avg_factuality_score"),
                func.coalesce(func.sum(GenerationRun.estimated_cost), 0.0).label("total_cost_usd"),
                func.coalesce(func.avg(latest_revision.c.edit_ratio), 0.0).label("avg_edit_ratio"),
                func.coalesce(func.avg(latest_revision.c.edit_distance), 0.0).label("avg_edit_distance"),
            )
            .join(GenerationRun, GenerationRun.model_id == AIModel.id)
            .outerjoin(latest_revision, latest_revision.c.run_id == GenerationRun.id)
        )

        if channel:
            stmt = stmt.join(PromptTemplate, PromptTemplate.id == GenerationRun.template_id).where(
                PromptTemplate.target_channel == channel
            )
        if product_id:
            stmt = stmt.where(GenerationRun.product_id == product_id)
        if start_date:
            stmt = stmt.where(GenerationRun.created_at >= start_date)
        if end_date:
            stmt = stmt.where(GenerationRun.created_at <= end_date)

        stmt = stmt.group_by(
            AIModel.id,
            AIModel.model_code,
            AIModel.provider,
            AIModel.is_local,
        ).order_by(AIModel.model_code.asc())

        results = db.execute(stmt).all()
        output = []
        for row in results:
            output.append(
                {
                    "model_id": row.model_id,
                    "model_code": row.model_code,
                    "provider": row.provider,
                    "is_local": row.is_local,
                    "total_runs": int(row.total_runs),
                    "avg_latency_ms": round(float(row.avg_latency_ms), 2),
                    "avg_factuality_score": round(float(row.avg_factuality_score), 4) if row.avg_factuality_score is not None else None,
                    "avg_edit_ratio": round(float(row.avg_edit_ratio), 4),
                    "avg_edit_distance": round(float(row.avg_edit_distance), 2),
                    "total_cost_usd": Decimal(str(round(row.total_cost_usd, 6))),
                }
            )
        return output

    @staticmethod
    def get_dataset_for_export(
        db: Session,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        """
        Trích xuất trọn vẹn tập dữ liệu thực nghiệm phục vụ viết báo cáo khoa học.
        Bao gồm Prompt, AI output, Final Human Edited output và các chỉ số đo lường.
        """
        latest_rev_subquery = (
            select(
                ContentRevision.run_id,
                func.max(ContentRevision.version_no).label("max_version"),
            )
            .group_by(ContentRevision.run_id)
            .subquery()
        )

        latest_revision = (
            select(
                ContentRevision.run_id,
                ContentRevision.edited_content,
                ContentRevision.edit_distance,
                ContentRevision.edit_ratio,
            )
            .join(
                latest_rev_subquery,
                (ContentRevision.run_id == latest_rev_subquery.c.run_id)
                & (ContentRevision.version_no == latest_rev_subquery.c.max_version),
            )
            .subquery()
        )

        stmt = (
            select(
                GenerationRun.id.label("run_id"),
                AIModel.model_code,
                AIModel.is_local,
                GenerationRun.compiled_prompt,
                GenerationRun.generated_text,
                latest_revision.c.edited_content.label("final_edited_text"),
                func.coalesce(latest_revision.c.edit_distance, 0).label("edit_distance"),
                func.coalesce(latest_revision.c.edit_ratio, 0.0).label("edit_ratio"),
                GenerationRun.factuality_score,
                GenerationRun.latency_ms,
                GenerationRun.estimated_cost,
                GenerationRun.status,
                GenerationRun.created_at,
            )
            .join(AIModel, AIModel.id == GenerationRun.model_id)
            .outerjoin(latest_revision, latest_revision.c.run_id == GenerationRun.id)
        )

        if start_date:
            stmt = stmt.where(GenerationRun.created_at >= start_date)
        if end_date:
            stmt = stmt.where(GenerationRun.created_at <= end_date)

        stmt = stmt.order_by(GenerationRun.created_at.desc())
        rows = db.execute(stmt).all()

        dataset = []
        for r in rows:
            dataset.append(
                {
                    "run_id": r.run_id,
                    "model_code": r.model_code,
                    "is_local": r.is_local,
                    "evidence_context": r.compiled_prompt,  # Hoặc trích đoạn evidence
                    "compiled_prompt": r.compiled_prompt,
                    "generated_text": r.generated_text,
                    "final_edited_text": r.final_edited_text,
                    "edit_distance": int(r.edit_distance),
                    "edit_ratio": round(float(r.edit_ratio), 4),
                    "factuality_score": round(float(r.factuality_score), 4) if r.factuality_score is not None else None,
                    "latency_ms": round(float(r.latency_ms), 2),
                    "estimated_cost": Decimal(str(r.estimated_cost)),
                    "status": r.status,
                    "created_at": r.created_at,
                }
            )
        return dataset
