import uuid
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


# ================= FARM SCHEMAS =================
class FarmBase(BaseModel):
    name: str = Field(..., max_length=255, description="Tên nông trại")
    location: str = Field(..., max_length=500, description="Địa chỉ / Vị trí nông trại")
    standards: Optional[str] = Field(None, max_length=255, description="Chứng nhận tiêu chuẩn: VietGAP, GlobalGAP...")


class FarmCreate(FarmBase):
    pass


class FarmUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=255)
    location: Optional[str] = Field(None, max_length=500)
    standards: Optional[str] = Field(None, max_length=255)


class FarmResponse(FarmBase):
    id: uuid.UUID

    model_config = ConfigDict(from_attributes=True)


# ================= PRODUCT SCHEMAS =================
class ProductBase(BaseModel):
    name: str = Field(..., max_length=255, description="Tên sản phẩm nông nghiệp")
    sku: str = Field(..., max_length=100, description="Mã SKU định danh sản phẩm")
    price: Decimal = Field(..., ge=0, description="Giá bán sản phẩm (VND)")


class ProductCreate(ProductBase):
    farm_id: uuid.UUID = Field(..., description="ID của nông trại sở hữu")


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=255)
    sku: Optional[str] = Field(None, max_length=100)
    price: Optional[Decimal] = Field(None, ge=0)
    farm_id: Optional[uuid.UUID] = None


class ProductResponse(ProductBase):
    id: uuid.UUID
    farm_id: uuid.UUID

    model_config = ConfigDict(from_attributes=True)


class ProductDetailResponse(ProductResponse):
    farm: Optional[FarmResponse] = None
    total_evidences: Optional[int] = 0

    model_config = ConfigDict(from_attributes=True)
