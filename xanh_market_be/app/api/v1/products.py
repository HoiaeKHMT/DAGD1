import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ResourceNotFoundException, ValidationException
from app.repositories.farm_product_repo import FarmRepository, ProductRepository
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.farm_product_schema import (
    FarmResponse,
    ProductCreate,
    ProductDetailResponse,
    ProductResponse,
    ProductUpdate,
)

router = APIRouter(prefix="/products", tags=["1. Products"])


@router.get("", response_model=APIResponse[PaginatedData[ProductResponse]])
def list_products(
    farm_id: Optional[uuid.UUID] = Query(None, description="Lọc theo nông trại"),
    keyword: Optional[str] = Query(None, description="Tìm theo tên hoặc SKU"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * limit
    items, total = ProductRepository.list(
        db=db, farm_id=farm_id, keyword=keyword, skip=skip, limit=limit
    )
    data = PaginatedData[ProductResponse](
        total=total,
        items=[ProductResponse.model_validate(p) for p in items],
        page=page,
        limit=limit,
    )
    return APIResponse(data=data, message="Lấy danh sách sản phẩm thành công")


@router.post("", response_model=APIResponse[ProductResponse], status_code=status.HTTP_201_CREATED)
def create_product(
    product_in: ProductCreate,
    db: Session = Depends(get_db),
):
    # Kiểm tra tồn tại của Farm
    farm = FarmRepository.get_by_id(db, product_in.farm_id)
    if not farm:
        raise ResourceNotFoundException("Nông trại", product_in.farm_id)

    # Kiểm tra SKU trùng lặp
    existing = ProductRepository.get_by_sku(db, product_in.sku)
    if existing:
        raise ValidationException(f"Mã SKU '{product_in.sku}' đã tồn tại trong hệ thống")

    product = ProductRepository.create(db=db, product_in=product_in)
    return APIResponse(
        data=ProductResponse.model_validate(product),
        message="Thêm sản phẩm mới thành công",
    )


@router.get("/{product_id}", response_model=APIResponse[ProductDetailResponse])
def get_product(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    product = ProductRepository.get_by_id(db=db, product_id=product_id)
    if not product:
        raise ResourceNotFoundException("Sản phẩm", product_id)

    total_evidences = ProductRepository.count_evidences(db=db, product_id=product_id)
    farm_resp = FarmResponse.model_validate(product.farm) if product.farm else None

    detail_data = ProductDetailResponse(
        id=product.id,
        farm_id=product.farm_id,
        name=product.name,
        sku=product.sku,
        price=product.price,
        farm=farm_resp,
        total_evidences=total_evidences,
    )
    return APIResponse(data=detail_data)


@router.put("/{product_id}", response_model=APIResponse[ProductResponse])
def update_product(
    product_id: uuid.UUID,
    product_in: ProductUpdate,
    db: Session = Depends(get_db),
):
    product = ProductRepository.get_by_id(db=db, product_id=product_id)
    if not product:
        raise ResourceNotFoundException("Sản phẩm", product_id)

    if product_in.farm_id:
        farm = FarmRepository.get_by_id(db, product_in.farm_id)
        if not farm:
            raise ResourceNotFoundException("Nông trại", product_in.farm_id)

    if product_in.sku and product_in.sku != product.sku:
        existing = ProductRepository.get_by_sku(db, product_in.sku)
        if existing:
            raise ValidationException(f"Mã SKU '{product_in.sku}' đã được sử dụng")

    updated = ProductRepository.update(db=db, db_product=product, product_in=product_in)
    return APIResponse(data=ProductResponse.model_validate(updated), message="Cập nhật sản phẩm thành công")


@router.delete("/{product_id}", response_model=APIResponse[dict])
def delete_product(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    product = ProductRepository.get_by_id(db=db, product_id=product_id)
    if not product:
        raise ResourceNotFoundException("Sản phẩm", product_id)
    ProductRepository.delete(db=db, db_product=product)
    return APIResponse(data={"id": str(product_id)}, message="Xóa sản phẩm thành công")
