import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.farm_product_schema import (
    ProductCreate,
    ProductDetailResponse,
    ProductResponse,
    ProductUpdate,
)
from app.services.product_service import ProductService

router = APIRouter(prefix="/products", tags=["1. Products"])


@router.get("", response_model=APIResponse[PaginatedData[ProductResponse]])
def list_products(
    farm_id: Optional[uuid.UUID] = Query(None, description="Lọc theo nông trại"),
    keyword: Optional[str] = Query(None, description="Tìm theo tên hoặc SKU"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    items, total = ProductService.list_products(
        db=db, farm_id=farm_id, keyword=keyword, page=page, limit=limit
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
    product = ProductService.create_product(db=db, product_in=product_in)
    return APIResponse(
        data=ProductResponse.model_validate(product),
        message="Thêm sản phẩm mới thành công",
    )


@router.get("/{product_id}", response_model=APIResponse[ProductDetailResponse])
def get_product(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    detail_data = ProductService.get_product_detail(db=db, product_id=product_id)
    return APIResponse(data=detail_data)


@router.put("/{product_id}", response_model=APIResponse[ProductResponse])
def update_product(
    product_id: uuid.UUID,
    product_in: ProductUpdate,
    db: Session = Depends(get_db),
):
    updated = ProductService.update_product(
        db=db, product_id=product_id, product_in=product_in
    )
    return APIResponse(
        data=ProductResponse.model_validate(updated),
        message="Cập nhật sản phẩm thành công",
    )


@router.delete("/{product_id}", response_model=APIResponse[dict])
def delete_product(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    ProductService.delete_product(db=db, product_id=product_id)
    return APIResponse(data={"id": str(product_id)}, message="Xóa sản phẩm thành công")
