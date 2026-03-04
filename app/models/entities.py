import enum
from datetime import datetime, timezone
from sqlalchemy import (
    BigInteger, Boolean, CheckConstraint, Column, DateTime,
    Enum, ForeignKey, Integer, Numeric, String, func,
)
from sqlalchemy.orm import relationship
from app.database import Base


class UserRole(str, enum.Enum):
    USER = "USER"
    SELLER = "SELLER"
    ADMIN = "ADMIN"


class ProductStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    ARCHIVED = "ARCHIVED"


class OrderStatus(str, enum.Enum):
    CREATED = "CREATED"
    PAYMENT_PENDING = "PAYMENT_PENDING"
    PAID = "PAID"
    SHIPPED = "SHIPPED"
    COMPLETED = "COMPLETED"
    CANCELED = "CANCELED"


class DiscountType(str, enum.Enum):
    PERCENTAGE = "PERCENTAGE"
    FIXED_AMOUNT = "FIXED_AMOUNT"


class OperationType(str, enum.Enum):
    CREATE_ORDER = "CREATE_ORDER"
    UPDATE_ORDER = "UPDATE_ORDER"


ORDER_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.CREATED:         {OrderStatus.PAYMENT_PENDING, OrderStatus.CANCELED},
    OrderStatus.PAYMENT_PENDING: {OrderStatus.PAID, OrderStatus.CANCELED},
    OrderStatus.PAID:            {OrderStatus.SHIPPED},
    OrderStatus.SHIPPED:         {OrderStatus.COMPLETED},
    OrderStatus.COMPLETED:       set(),
    OrderStatus.CANCELED:        set(),
}


class User(Base):
    __tablename__ = "users"

    id         = Column(BigInteger, primary_key=True, index=True)
    username   = Column(String(50), unique=True, nullable=False)
    password   = Column(String(255), nullable=False)
    role       = Column(Enum(UserRole, name="user_role"), nullable=False, default=UserRole.USER)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price > 0", name="chk_product_price"),
        CheckConstraint("stock >= 0", name="chk_product_stock"),
    )

    id          = Column(BigInteger, primary_key=True, index=True)
    name        = Column(String(255), nullable=False)
    description = Column(String(4000))
    price       = Column(Numeric(12, 2), nullable=False)
    stock       = Column(Integer, nullable=False)
    category    = Column(String(100), nullable=False)
    status      = Column(Enum(ProductStatus, name="product_status"), nullable=False, default=ProductStatus.ACTIVE)
    seller_id   = Column(BigInteger, ForeignKey("users.id"))
    created_at  = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at  = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class PromoCode(Base):
    __tablename__ = "promo_codes"

    id               = Column(BigInteger, primary_key=True, index=True)
    code             = Column(String(20), unique=True, nullable=False)
    discount_type    = Column(Enum(DiscountType, name="discount_type"), nullable=False)
    discount_value   = Column(Numeric(12, 2), nullable=False)
    min_order_amount = Column(Numeric(12, 2), nullable=False, default=0)
    max_uses         = Column(Integer, nullable=False)
    current_uses     = Column(Integer, nullable=False, default=0)
    valid_from       = Column(DateTime(timezone=True), nullable=False)
    valid_until      = Column(DateTime(timezone=True), nullable=False)
    active           = Column(Boolean, nullable=False, default=True)


class Order(Base):
    __tablename__ = "orders"

    id              = Column(BigInteger, primary_key=True, index=True)
    user_id         = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    status          = Column(Enum(OrderStatus, name="order_status"), nullable=False, default=OrderStatus.CREATED)
    promo_code_id   = Column(BigInteger, ForeignKey("promo_codes.id"), nullable=True)
    total_amount    = Column(Numeric(12, 2), nullable=False, default=0)
    discount_amount = Column(Numeric(12, 2), nullable=False, default=0)
    created_at      = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at      = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan", lazy="joined")


class OrderItem(Base):
    __tablename__ = "order_items"

    id             = Column(BigInteger, primary_key=True, index=True)
    order_id       = Column(BigInteger, ForeignKey("orders.id"), nullable=False)
    product_id     = Column(BigInteger, ForeignKey("products.id"), nullable=False)
    quantity       = Column(Integer, nullable=False)
    price_at_order = Column(Numeric(12, 2), nullable=False)

    order = relationship("Order", back_populates="items")


class UserOperation(Base):
    __tablename__ = "user_operations"

    id             = Column(BigInteger, primary_key=True, index=True)
    user_id        = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    operation_type = Column(Enum(OperationType, name="operation_type"), nullable=False)
    created_at     = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
