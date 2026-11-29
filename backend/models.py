from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Enum, Table
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from .database import Base

class UserRole(enum.Enum):
    ADMIN = "admin"
    CUSTOMER = "customer"

class OrderStatus(enum.Enum):
    PENDING = "pending"
    PREPARING = "preparing"
    COMPLETED = "completed"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"

class PaymentMethod(enum.Enum):
    RAZORPAY = "razorpay"
    CASH = "cash" # Keep cash as a fallback if needed, or remove if strictly online


class RefundType(enum.Enum):
    ORDER_CANCELLATION = "order_cancellation"
    OVERTIME_CANCELLATION = "overtime_cancellation"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    full_name = Column(String, nullable=True)
    email = Column(String, nullable=True)
    hashed_password = Column(String)
    role = Column(Enum(UserRole), default=UserRole.CUSTOMER)
    mobile_number = Column(String, nullable=True) # Required for new registrations
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    

    orders = relationship("Order", back_populates="customer")

class MenuItem(Base):
    __tablename__ = "menu_items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    description = Column(String)
    price = Column(Float)
    cost_price = Column(Float)  # For profit calculation
    image_url = Column(String, nullable=True)
    category = Column(String, index=True)
    is_available = Column(Integer, default=1) # 1 for True, 0 for False

class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("users.id"))
    customer_name_snapshot = Column(String, nullable=True)
    total_amount = Column(Float)
    status = Column(Enum(OrderStatus), default=OrderStatus.PENDING)
    payment_method = Column(Enum(PaymentMethod, values_callable=lambda obj: [e.value for e in obj]), default=PaymentMethod.CASH)
    pickup_time = Column(String, nullable=True)
    refund_amount = Column(Float, default=0.0)
    refund_type = Column(Enum(RefundType), nullable=True)
    razorpay_order_id = Column(String, nullable=True)
    razorpay_payment_id = Column(String, nullable=True)
    razorpay_signature = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    customer = relationship("User", back_populates="orders")
    items = relationship("OrderItem", back_populates="order")

    @property
    def customer_username(self):
        return self.customer.username if self.customer else "Unknown"

    @property
    def customer_name(self):
         # Return the snapshot name if available, otherwise fall back to current user's full name, then username
        if hasattr(self, 'customer_name_snapshot') and self.customer_name_snapshot:
             return self.customer_name_snapshot
        return self.customer.full_name if self.customer and self.customer.full_name else (self.customer.username if self.customer else "Unknown")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    menu_item_id = Column(Integer, ForeignKey("menu_items.id"))
    quantity = Column(Integer)
    price_at_order = Column(Float) # Store price at time of order

    order = relationship("Order", back_populates="items")
    menu_item = relationship("MenuItem")

    @property
    def menu_item_name(self):
        return self.menu_item.name if self.menu_item else "Unknown Item"

    @property
    def image_url(self):
        return self.menu_item.image_url if self.menu_item else ""


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True)
    customer_id = Column(Integer, ForeignKey("users.id"))
    rating = Column(Integer)
    review = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    customer = relationship("User")
    order = relationship("Order")

    @property
    def customer_username(self):
        return self.customer.username if self.customer else "unknown"

    @property
    def customer_name(self):
        # Prefer customer's full name, fall back to order snapshot or username
        if self.customer and getattr(self.customer, 'full_name', None):
            return self.customer.full_name
        if self.order and getattr(self.order, 'customer_name', None):
            return self.order.customer_name
        return self.customer.username if self.customer else "Unknown"
