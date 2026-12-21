from pydantic import BaseModel, Field, EmailStr

class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=10)
    role: str = "Viewer"

class ProductCreate(BaseModel):
    sku: str
    name: str
    category: str = "General"
    stock: int = Field(ge=0)
    reorder_level: int = Field(ge=0)
    unit_price: float = Field(ge=0)

class SaleCreate(BaseModel):
    product_name: str
    quantity: int = Field(gt=0)
    amount: float = Field(ge=0)
    customer: str

class PurchaseCreate(BaseModel):
    product_name: str
    quantity: int = Field(gt=0)
    reason: str = ""
