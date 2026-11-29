from pydantic import BaseModel, field_validator
from typing import List, Optional
from datetime import datetime
from enum import Enum
import re

class UserRole(str, Enum):
    ADMIN = "admin"
    CUSTOMER = "customer"

class OrderStatus(str, Enum):
    PENDING = "pending"
    PREPARING = "preparing"
    COMPLETED = "completed"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"

class PaymentMethod(str, Enum):
    RAZORPAY = "razorpay"
    CASH = "cash"

class RefundType(str, Enum):
    ORDER_CANCELLATION = "order_cancellation"
    OVERTIME_CANCELLATION = "overtime_cancellation"

# User Schemas
class UserBase(BaseModel):
    username: str
    full_name: Optional[str] = None
    email: Optional[str] = None
    mobile_number: Optional[str] = None

class UserCreate(UserBase):
    password: str

    @field_validator('username')
    @classmethod
    def validate_username(cls, v):
        if not re.match(r'^[A-Za-z]+$', v):
            raise ValueError('Username must only contain alphabetical characters (no numbers or special characters)')
        return v

    @field_validator('full_name')
    @classmethod
    def validate_full_name(cls, v):
        if v and not re.match(r'^[A-Za-z ]+$', v):
            raise ValueError('Full name must only contain alphabetical characters and spaces')
        return v

    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not re.search(r'[A-Za-z]', v):
            raise ValueError('Password must contain at least one letter')
        if not re.search(r'[0-9]', v):
            raise ValueError('Password must contain at least one number')
        if not re.search(r'[!@#$%^&*()_+\-=\[\]{};\':\"\\|,.<>\/?`~]', v):
            raise ValueError('Password must contain at least one special character')
        return v

    @field_validator('mobile_number')
    @classmethod
    def validate_mobile_number(cls, v):
        if not v:
            raise ValueError('Mobile number is required')
        if not re.match(r'^[6-9]\d{9}$', v):
            raise ValueError('Invalid Indian mobile number. Must be 10 digits and start with 6-9.')
        return v

    @field_validator('email')
    @classmethod
    def validate_gmail(cls, v):
        if v and not v.lower().endswith('@gmail.com'):
            raise ValueError('Only @gmail.com email addresses are allowed')
        return v

class UserResponse(UserBase):
    id: int

    class Config:
        from_attributes = True


# Token Schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None

# Menu Item Schemas
class MenuItemBase(BaseModel):
    name: str
    description: str
    price: float
    cost_price: float
    category: str
    image_url: Optional[str] = None
    is_available: bool = True

    @field_validator('name', 'category')
    @classmethod
    def to_uppercase(cls, v: str) -> str:
        return v.upper().strip() if v else v

class MenuItemCreate(MenuItemBase):
    pass

class MenuItemResponse(MenuItemBase):
    id: int

    class Config:
        from_attributes = True

# Order Schemas
class OrderItemBase(BaseModel):
    menu_item_id: int
    quantity: int

class OrderItemCreate(OrderItemBase):
    pass

class OrderItemResponse(OrderItemBase):
    id: int
    price_at_order: float
    menu_item_name: str
    image_url: Optional[str] = None

    class Config:
        from_attributes = True

class OrderBase(BaseModel):
    total_amount: float

class OrderCreate(BaseModel):
    items: List[OrderItemBase]
    payment_method: PaymentMethod = PaymentMethod.CASH
    pickup_time: Optional[str] = None
    razorpay_order_id: Optional[str] = None
    razorpay_payment_id: Optional[str] = None
    razorpay_signature: Optional[str] = None

class OrderResponse(OrderBase):
    id: int
    customer_id: int
    customer_username: str
    customer_name: Optional[str] = None
    status: OrderStatus
    payment_method: PaymentMethod
    pickup_time: Optional[str] = None
    refund_amount: float = 0.0
    refund_type: Optional[RefundType] = None
    created_at: datetime
    items: List[OrderItemResponse]

    class Config:
        from_attributes = True


# Feedback Schemas
class FeedbackCreate(BaseModel):
    order_id: Optional[int] = None
    rating: int
    review: Optional[str] = None

class FeedbackResponse(BaseModel):
    id: int
    order_id: Optional[int] = None
    customer_id: int
    customer_username: Optional[str] = None
    customer_name: Optional[str] = None
    rating: int
    review: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
