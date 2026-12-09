import uuid
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator, EmailStr

class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=12, max_length=128)

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

class TokenRead(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class UserRead(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: str
    is_active: bool

class ProductCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=150)
    model_reference: str = Field(min_length=1, max_length=80)
    category_id: uuid.UUID | None = None
    brand_id: uuid.UUID | None = None
    description: str | None = None

class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    model_reference: str
    category_id: uuid.UUID | None
    brand_id: uuid.UUID | None
    description: str | None
    is_active: bool
    created_at: datetime

class VariantCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    size_id: uuid.UUID
    color_id: uuid.UUID
    sku: str = Field(default_factory=lambda: "SKU-" + uuid.uuid4().hex.upper(), min_length=1, max_length=100)
    barcode: str | None = Field(default=None, max_length=64)
    minimum_quantity: int = Field(default=0, ge=0, le=2147483647, strict=True)

class VariantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    product_id: uuid.UUID
    size_id: uuid.UUID
    color_id: uuid.UUID
    sku: str
    barcode: str | None
    is_active: bool

class VariantInventoryRead(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    product_name: str
    model_reference: str
    size_id: uuid.UUID
    size_name: str
    color_id: uuid.UUID
    color_name: str
    sku: str
    barcode: str | None
    is_active: bool
    quantity: int
    minimum_quantity: int
    low_stock: bool
    out_of_stock: bool = False

class SizeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    sort_order: int
    is_active: bool

class ColorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    hex_code: str | None
    is_active: bool

class StockRead(BaseModel):
    variant_id: uuid.UUID
    quantity: int
    minimum_quantity: int
    low_stock: bool
    out_of_stock: bool = False

class MinimumStockUpdate(BaseModel):
    minimum_quantity: int = Field(ge=0, le=2147483647, strict=True)

class MovementCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    variant_id: uuid.UUID
    movement_type: Literal["IN", "OUT", "ADJUSTMENT"]
    quantity: int = Field(gt=0, le=2147483647, strict=True)
    reason: str = Field(min_length=1, max_length=250)
    supplier_id: uuid.UUID | None = None
    adjustment_direction: Literal["INCREASE", "DECREASE"] | None = None
    expected_stock: int | None = Field(default=None, ge=0, le=2147483647, strict=True)
    reference: str | None = Field(default=None, max_length=100)

    @model_validator(mode="after")
    def check_adjustment(self):
        if (self.movement_type == "ADJUSTMENT") != (self.adjustment_direction is not None):
            raise ValueError("Dirección requerida únicamente para ajustes")
        if self.expected_stock is not None and self.movement_type != "ADJUSTMENT":
            raise ValueError("Saldo esperado permitido únicamente para ajustes")
        return self

class MovementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    variant_id: uuid.UUID
    user_id: uuid.UUID
    supplier_id: uuid.UUID | None
    movement_type: str
    adjustment_direction: str | None
    quantity: int
    stock_before: int
    stock_after: int
    reason: str
    reference: str | None
    created_at: datetime


class MovementHistoryRead(MovementRead):
    sku: str
    product_id: uuid.UUID
    product_name: str
    model_reference: str
    size_name: str
    color_name: str
    user_name: str
    supplier_name: str | None = None

class ReconciliationRead(BaseModel):
    variant_id: uuid.UUID
    sku: str
    product_name: str
    size_name: str
    color_name: str
    quantity: int | None
    ledger_quantity: int
    difference: int | None
    movement_count: int
    consistent: bool

class StockSummary(BaseModel):
    variants: int
    units: int
    low_stock: int
    out_of_stock: int
    movements: int
