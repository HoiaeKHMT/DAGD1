import uuid
from datetime import datetime
from typing import List, Optional, Union
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.analytics_service import AnalyticsService
from app.schemas.common import APIResponse
from app.schemas.analytics_schema import ExportDatasetItem, ModelBenchmarkResponse

router = APIRouter(prefix="/analytics", tags=["8. Benchmark & Analytics"])


@router.get("/model-benchmarks", response_model=APIResponse[ModelBenchmarkResponse])
def get_model_benchmarks(
    start_date: Optional[datetime] = Query(None, description="Thời gian bắt đầu"),
    end_date: Optional[datetime] = Query(None, description="Thời gian kết thúc"),
    channel: Optional[str] = Query(None, description="Kênh tiếp thị"),
    product_id: Optional[uuid.UUID] = Query(None, description="ID sản phẩm cụ thể"),
    db: Session = Depends(get_db),
):
    result = AnalyticsService.get_model_benchmarks(
        db=db,
        start_date=start_date,
        end_date=end_date,
        channel=channel,
        product_id=product_id,
    )
    return APIResponse(data=result, message="Lấy số liệu benchmark thành công")


@router.get("/export-dataset")
def export_dataset(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    format: str = Query("json", description="Định dạng xuất: json hoặc csv"),
    db: Session = Depends(get_db),
):
    if format.lower() == "csv":
        csv_content = AnalyticsService.export_dataset(
            db=db,
            start_date=start_date,
            end_date=end_date,
            format_type="csv",
        )
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={
                "Content-Disposition": "attachment; filename=xanh_market_benchmark_dataset.csv"
            },
        )

    # Format JSON
    items = AnalyticsService.export_dataset(
        db=db,
        start_date=start_date,
        end_date=end_date,
        format_type="json",
    )
    return APIResponse(data=items, message="Xuất dữ liệu thực nghiệm thành công")
