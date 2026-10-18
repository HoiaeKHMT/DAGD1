import uuid
from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class ModelBenchmarkMetric(BaseModel):
    model_id: uuid.UUID
    model_code: str
    provider: str
    is_local: bool
    total_runs: int
    avg_latency_ms: float
    avg_factuality_score: Optional[float] = None
    avg_edit_ratio: float
    avg_edit_distance: float
    total_cost_usd: Decimal

    model_config = ConfigDict(from_attributes=True)


class TimeRange(BaseModel):
    from_date: datetime = Field(..., serialization_alias="from", validation_alias="from")
    to_date: datetime = Field(..., serialization_alias="to", validation_alias="to")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ModelBenchmarkResponse(BaseModel):
    time_range: TimeRange
    metrics: List[ModelBenchmarkMetric]

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ExportDatasetItem(BaseModel):
    run_id: uuid.UUID
    model_code: str
    is_local: bool
    evidence_context: str
    compiled_prompt: str
    generated_text: str
    final_edited_text: Optional[str] = None
    edit_distance: int
    edit_ratio: float
    factuality_score: Optional[float] = None
    latency_ms: float
    estimated_cost: Decimal
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
