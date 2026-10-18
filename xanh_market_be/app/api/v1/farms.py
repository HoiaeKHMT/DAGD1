import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ResourceNotFoundException
from app.repositories.farm_product_repo import FarmRepository
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.farm_product_schema import FarmCreate, FarmResponse, FarmUpdate

router = APIRouter(prefix="/farms", tags=["1. Farms"])


@router.get("", response_model=APIResponse[PaginatedData[FarmResponse]])
def list_farms(
    page: int = Query(1, ge=1, description="Số trang"),
    limit: int = Query(20, ge=1, le=100, description="Số lượng mỗi trang"),
    search: Optional[str] = Query(None, description="Tìm kiếm theo tên hoặc địa điểm"),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * limit
    items, total = FarmRepository.list(db=db, skip=skip, limit=limit, search=search)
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
    farm = FarmRepository.create(db=db, farm_in=farm_in)
    return APIResponse(
        data=FarmResponse.model_validate(farm),
        message="Thêm nông trại mới thành công",
    )


@router.get("/{farm_id}", response_model=APIResponse[FarmResponse])
def get_farm(
    farm_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    farm = FarmRepository.get_by_id(db=db, farm_id=farm_id)
    if not farm:
        raise ResourceNotFoundException("Nông trại", farm_id)
    return APIResponse(data=FarmResponse.model_validate(farm))


@router.put("/{farm_id}", response_model=APIResponse[FarmResponse])
def update_farm(
    farm_id: uuid.UUID,
    farm_in: FarmUpdate,
    db: Session = Depends(get_db),
):
    farm = FarmRepository.get_by_id(db=db, farm_id=farm_id)
    if not farm:
        raise ResourceNotFoundException("Nông trại", farm_id)
    updated = FarmRepository.update(db=db, db_farm=farm, farm_in=farm_in)
    return APIResponse(data=FarmResponse.model_validate(updated), message="Cập nhật thông tin nông trại thành công")


@router.delete("/{farm_id}", response_model=APIResponse[dict])
def delete_farm(
    farm_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    farm = FarmRepository.get_by_id(db=db, farm_id=farm_id)
    if not farm:
        raise ResourceNotFoundException("Nông trại", farm_id)
    FarmRepository.delete(db=db, db_farm=farm)
    return APIResponse(data={"id": str(farm_id)}, message="Xóa nông trại thành công")
