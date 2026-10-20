import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.farm_product_schema import FarmCreate, FarmResponse, FarmUpdate
from app.services.farm_service import FarmService

router = APIRouter(prefix="/farms", tags=["1. Farms"])


@router.get("", response_model=APIResponse[PaginatedData[FarmResponse]])
def list_farms(
    page: int = Query(1, ge=1, description="Số trang"),
    limit: int = Query(20, ge=1, le=100, description="Số lượng mỗi trang"),
    search: Optional[str] = Query(None, description="Tìm kiếm theo tên hoặc địa điểm"),
    db: Session = Depends(get_db),
):
    items, total = FarmService.list_farms(db=db, page=page, limit=limit, search=search)
    data = PaginatedData[FarmResponse](
        total=total,
        items=[FarmResponse.model_validate(f) for f in items],
        page=page,
        limit=limit,
    )
    return APIResponse(data=data, message="Lấy danh sách nông trại thành công")


@router.post("", response_model=APIResponse[FarmResponse], status_code=status.HTTP_201_CREATED)
def create_farm(
    farm_in: FarmCreate,
    db: Session = Depends(get_db),
):
    farm = FarmService.create_farm(db=db, farm_in=farm_in)
    return APIResponse(
        data=FarmResponse.model_validate(farm),
        message="Thêm nông trại mới thành công",
    )


@router.get("/{farm_id}", response_model=APIResponse[FarmResponse])
def get_farm(
    farm_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    farm = FarmService.get_farm_by_id(db=db, farm_id=farm_id)
    return APIResponse(data=FarmResponse.model_validate(farm))


@router.put("/{farm_id}", response_model=APIResponse[FarmResponse])
def update_farm(
    farm_id: uuid.UUID,
    farm_in: FarmUpdate,
    db: Session = Depends(get_db),
):
    updated = FarmService.update_farm(db=db, farm_id=farm_id, farm_in=farm_in)
    return APIResponse(
        data=FarmResponse.model_validate(updated),
        message="Cập nhật thông tin nông trại thành công",
    )


@router.delete("/{farm_id}", response_model=APIResponse[dict])
def delete_farm(
    farm_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    FarmService.delete_farm(db=db, farm_id=farm_id)
    return APIResponse(data={"id": str(farm_id)}, message="Xóa nông trại thành công")
