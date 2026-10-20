import uuid
from typing import Optional, Tuple, List
from sqlalchemy.orm import Session

from app.core.exceptions import ResourceNotFoundException, ValidationException
from app.models.farm_product import Farm
from app.repositories.farm_product_repo import FarmRepository
from app.schemas.farm_product_schema import FarmCreate, FarmUpdate


class FarmService:
    """Tầng xử lý logic nghiệp vụ cho Nông trại (Farm)."""

    @classmethod
    def list_farms(
        cls,
        db: Session,
        page: int = 1,
        limit: int = 20,
        search: Optional[str] = None,
    ) -> Tuple[List[Farm], int]:
        skip = (page - 1) * limit
        return FarmRepository.list(db=db, skip=skip, limit=limit, search=search)

    @classmethod
    def get_farm_by_id(cls, db: Session, farm_id: uuid.UUID) -> Farm:
        farm = FarmRepository.get_by_id(db=db, farm_id=farm_id)
        if not farm:
            raise ResourceNotFoundException("Nông trại", farm_id)
        return farm

    @classmethod
    def create_farm(cls, db: Session, farm_in: FarmCreate) -> Farm:
        # Nghiệp vụ: Kiểm tra tên nông trại không được để khoảng trắng vô nghĩa
        if not farm_in.name.strip():
            raise ValidationException("Tên nông trại không được để trống")
        return FarmRepository.create(db=db, farm_in=farm_in)

    @classmethod
    def update_farm(cls, db: Session, farm_id: uuid.UUID, farm_in: FarmUpdate) -> Farm:
        farm = cls.get_farm_by_id(db=db, farm_id=farm_id)
        return FarmRepository.update(db=db, db_farm=farm, farm_in=farm_in)

    @classmethod
    def delete_farm(cls, db: Session, farm_id: uuid.UUID) -> None:
        farm = cls.get_farm_by_id(db=db, farm_id=farm_id)
        FarmRepository.delete(db=db, db_farm=farm)
