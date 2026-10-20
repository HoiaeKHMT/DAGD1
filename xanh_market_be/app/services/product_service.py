import uuid
from typing import Optional, Tuple, List
from sqlalchemy.orm import Session

from app.core.exceptions import ResourceNotFoundException, ValidationException
from app.models.farm_product import Product
from app.repositories.farm_product_repo import FarmRepository, ProductRepository
from app.schemas.farm_product_schema import (
    FarmResponse,
    ProductCreate,
    ProductDetailResponse,
    ProductUpdate,
)


class ProductService:
    """Tầng xử lý logic nghiệp vụ cho Sản phẩm nông sản (Product)."""

    @classmethod
    def list_products(
        cls,
        db: Session,
        farm_id: Optional[uuid.UUID] = None,
        keyword: Optional[str] = None,
        page: int = 1,
        limit: int = 20,
    ) -> Tuple[List[Product], int]:
        skip = (page - 1) * limit
        return ProductRepository.list(
            db=db, farm_id=farm_id, keyword=keyword, skip=skip, limit=limit
        )

    @classmethod
    def get_product_by_id(cls, db: Session, product_id: uuid.UUID) -> Product:
        product = ProductRepository.get_by_id(db=db, product_id=product_id)
        if not product:
            raise ResourceNotFoundException("Sản phẩm", product_id)
        return product

    @classmethod
    def get_product_detail(cls, db: Session, product_id: uuid.UUID) -> ProductDetailResponse:
        product = cls.get_product_by_id(db=db, product_id=product_id)
        total_evidences = ProductRepository.count_evidences(db=db, product_id=product_id)
        farm_resp = FarmResponse.model_validate(product.farm) if product.farm else None

        return ProductDetailResponse(
            id=product.id,
            farm_id=product.farm_id,
            name=product.name,
            sku=product.sku,
            price=product.price,
            farm=farm_resp,
            total_evidences=total_evidences,
        )

    @classmethod
    def create_product(cls, db: Session, product_in: ProductCreate) -> Product:
        # 1. Nghiệp vụ: Xác thực nông trại tồn tại
        farm = FarmRepository.get_by_id(db, product_in.farm_id)
        if not farm:
            raise ResourceNotFoundException("Nông trại", product_in.farm_id)

        # 2. Nghiệp vụ: Kiểm tra tính duy nhất của mã SKU
        existing = ProductRepository.get_by_sku(db, product_in.sku)
        if existing:
            raise ValidationException(f"Mã SKU '{product_in.sku}' đã tồn tại trong hệ thống")

        return ProductRepository.create(db=db, product_in=product_in)

    @classmethod
    def update_product(
        cls, db: Session, product_id: uuid.UUID, product_in: ProductUpdate
    ) -> Product:
        product = cls.get_product_by_id(db=db, product_id=product_id)

        # Nếu có cập nhật nông trại, kiểm tra tồn tại
        if product_in.farm_id and product_in.farm_id != product.farm_id:
            farm = FarmRepository.get_by_id(db, product_in.farm_id)
            if not farm:
                raise ResourceNotFoundException("Nông trại", product_in.farm_id)

        # Nếu có cập nhật SKU, kiểm tra trùng lặp
        if product_in.sku and product_in.sku != product.sku:
            existing = ProductRepository.get_by_sku(db, product_in.sku)
            if existing and existing.id != product.id:
                raise ValidationException(f"Mã SKU '{product_in.sku}' đã được sử dụng")

        return ProductRepository.update(db=db, db_product=product, product_in=product_in)

    @classmethod
    def delete_product(cls, db: Session, product_id: uuid.UUID) -> None:
        product = cls.get_product_by_id(db=db, product_id=product_id)
        ProductRepository.delete(db=db, db_product=product)
