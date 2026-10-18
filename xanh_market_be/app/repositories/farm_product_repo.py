import uuid
from typing import List, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.farm_product import Farm, Product, EvidenceItem
from app.schemas.farm_product_schema import FarmCreate, FarmUpdate, ProductCreate, ProductUpdate


class FarmRepository:
    """Tầng Data Access cho Entity Farm."""

    @staticmethod
    def get_by_id(db: Session, farm_id: uuid.UUID) -> Optional[Farm]:
        stmt = select(Farm).where(Farm.id == farm_id)
        return db.scalar(stmt)

    @staticmethod
    def list(
        db: Session,
        skip: int = 0,
        limit: int = 20,
        search: Optional[str] = None,
    ) -> Tuple[List[Farm], int]:
        stmt = select(Farm)
        if search:
            stmt = stmt.where(Farm.name.ilike(f"%{search}%") | Farm.location.ilike(f"%{search}%"))

        # Tính tổng số lượng bản ghi thỏa điều kiện
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = db.scalar(count_stmt) or 0

        # Phân trang và sắp xếp
        items_stmt = stmt.order_by(Farm.name.asc()).offset(skip).limit(limit)
        items = list(db.scalars(items_stmt).all())
        return items, total

    @staticmethod
    def create(db: Session, farm_in: FarmCreate) -> Farm:
        db_farm = Farm(
            name=farm_in.name,
            location=farm_in.location,
            standards=farm_in.standards,
        )
        db.add(db_farm)
        db.commit()
        db.refresh(db_farm)
        return db_farm

    @staticmethod
    def update(db: Session, db_farm: Farm, farm_in: FarmUpdate) -> Farm:
        update_data = farm_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_farm, field, value)
        db.commit()
        db.refresh(db_farm)
        return db_farm

    @staticmethod
    def delete(db: Session, db_farm: Farm) -> bool:
        db.delete(db_farm)
        db.commit()
        return True


class ProductRepository:
    """Tầng Data Access cho Entity Product."""

    @staticmethod
    def get_by_id(db: Session, product_id: uuid.UUID) -> Optional[Product]:
        stmt = select(Product).where(Product.id == product_id)
        return db.scalar(stmt)

    @staticmethod
    def get_by_sku(db: Session, sku: str) -> Optional[Product]:
        stmt = select(Product).where(Product.sku == sku)
        return db.scalar(stmt)

    @staticmethod
    def list(
        db: Session,
        farm_id: Optional[uuid.UUID] = None,
        keyword: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[List[Product], int]:
        stmt = select(Product)
        if farm_id:
            stmt = stmt.where(Product.farm_id == farm_id)
        if keyword:
            stmt = stmt.where(Product.name.ilike(f"%{keyword}%") | Product.sku.ilike(f"%{keyword}%"))

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = db.scalar(count_stmt) or 0

        items_stmt = stmt.order_by(Product.name.asc()).offset(skip).limit(limit)
        items = list(db.scalars(items_stmt).all())
        return items, total

    @staticmethod
    def create(db: Session, product_in: ProductCreate) -> Product:
        db_product = Product(
            farm_id=product_in.farm_id,
            name=product_in.name,
            sku=product_in.sku,
            price=product_in.price,
        )
        db.add(db_product)
        db.commit()
        db.refresh(db_product)
        return db_product

    @staticmethod
    def update(db: Session, db_product: Product, product_in: ProductUpdate) -> Product:
        update_data = product_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_product, field, value)
        db.commit()
        db.refresh(db_product)
        return db_product

    @staticmethod
    def delete(db: Session, db_product: Product) -> bool:
        db.delete(db_product)
        db.commit()
        return True

    @staticmethod
    def count_evidences(db: Session, product_id: uuid.UUID) -> int:
        stmt = select(func.count()).select_from(EvidenceItem).where(EvidenceItem.product_id == product_id)
        return db.scalar(stmt) or 0
