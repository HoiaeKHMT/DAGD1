import csv
import io
import uuid
from datetime import datetime, timezone
from typing import Any, List, Optional
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.repositories.analytics_repo import AnalyticsRepository
from app.schemas.analytics_schema import (
    ModelBenchmarkMetric,
    ModelBenchmarkResponse,
    TimeRange,
    ExportDatasetItem,
)


class AnalyticsService:
    """Tầng Business Logic phục vụ tổng hợp chỉ số Benchmark và xuất dữ liệu nghiên cứu khoa học."""

    @classmethod
    def get_model_benchmarks(
        cls,
        db: Session,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        channel: Optional[str] = None,
        product_id: Optional[uuid.UUID] = None,
    ) -> ModelBenchmarkResponse:
        if start_date and end_date and start_date > end_date:
            raise AppException(
                status_code=400,
                code="VALIDATION_ERROR",
                message="Khoảng thời gian không hợp lệ: start_date không được lớn hơn end_date",
            )

        metrics_data = AnalyticsRepository.get_model_benchmarks(
            db=db,
            start_date=start_date,
            end_date=end_date,
            channel=channel,
            product_id=product_id,
        )

        metrics = [ModelBenchmarkMetric(**m) for m in metrics_data]

        from_d = start_date or datetime(2026, 1, 1, tzinfo=timezone.utc)
        to_d = end_date or datetime.now(timezone.utc)

        return ModelBenchmarkResponse(
            time_range=TimeRange(
                from_date=from_d,
                to_date=to_d,
            ),
            metrics=metrics,
        )

    @classmethod
    def export_dataset(
        cls,
        db: Session,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        format_type: str = "json",
    ) -> Any:
        if start_date and end_date and start_date > end_date:
            raise AppException(
                status_code=400,
                code="VALIDATION_ERROR",
                message="Khoảng thời gian không hợp lệ: start_date không được lớn hơn end_date",
            )

        rows = AnalyticsRepository.get_dataset_for_export(
            db=db,
            start_date=start_date,
            end_date=end_date,
        )

        if format_type.lower() == "csv":
            output = io.StringIO()
            if rows:
                writer = csv.DictWriter(output, fieldnames=list(rows[0].keys()))
                writer.writeheader()
                for r in rows:
                    writer.writerow(r)
            return output.getvalue()

        # Mặc định dạng JSON List
        return [ExportDatasetItem(**r) for r in rows]
