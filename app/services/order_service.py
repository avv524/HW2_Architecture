from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy.orm import Session

from app.config import settings
from app.exceptions.errors import BusinessException, ErrorCode
from app.models.entities import (
    Order, OrderItem, OrderStatus, Product, ProductStatus,
    PromoCode, DiscountType, UserOperation, OperationType,
)


# Публичные методы

def create_order(db: Session, user_id: int, items_data: list[dict],
                 promo_code_str: str | None) -> Order:
    # 1. Rate limit
    _check_rate_limit(db, user_id, OperationType.CREATE_ORDER)

    # 2. Нет активного заказа
    active = db.query(Order).filter(
        Order.user_id == user_id,
        Order.status.in_([OrderStatus.CREATED, OrderStatus.PAYMENT_PENDING])
    ).first()
    if active:
        raise BusinessException(ErrorCode.ORDER_HAS_ACTIVE, "User already has an active order")

    # 3–4. Проверка товаров и остатков
    products = _validate_products_and_stock(db, items_data)

    # 5. Резервирование остатков + создание заказа (одна транзакция)
    order = Order(user_id=user_id, status=OrderStatus.CREATED,
                  total_amount=Decimal("0"), discount_amount=Decimal("0"))
    db.add(order)
    db.flush()

    order_items = _build_order_items(order, items_data, products)
    for oi in order_items:
        db.add(oi)

    # 6–7. Snapshot цен + расчёт total
    total = _calc_total(order_items)
    order.total_amount = total

    # Промокод
    if promo_code_str:
        promo = _validate_promo_code(db, promo_code_str, total)
        discount = _calc_discount(promo, total)
        order.promo_code_id = promo.id
        order.discount_amount = discount
        order.total_amount = total - discount
        promo.current_uses += 1

    for i, product in enumerate(products):
        product.stock -= items_data[i]["quantity"]

    # 8. Фиксация операции
    db.add(UserOperation(user_id=user_id, operation_type=OperationType.CREATE_ORDER))
    db.commit()
    db.refresh(order)
    return order


def update_order(db: Session, order_id: int, user_id: int,
                 role: str, items_data: list[dict]) -> Order:
    order = _get_order(db, order_id)

    # 1. Проверка владельца
    if role != "ADMIN" and order.user_id != user_id:
        raise BusinessException(ErrorCode.ORDER_OWNERSHIP_VIOLATION, "Order belongs to another user")

    # 2. Только CREATED
    if order.status != OrderStatus.CREATED:
        raise BusinessException(ErrorCode.INVALID_STATE_TRANSITION,
                                f"Update only in CREATED state, current: {order.status.value}")

    # 3. Rate limit UPDATE
    _check_rate_limit(db, order.user_id, OperationType.UPDATE_ORDER)

    # 4. Возврат предыдущих остатков
    for oi in order.items:
        product = db.query(Product).filter(Product.id == oi.product_id).first()
        if product:
            product.stock += oi.quantity
            db.flush()

    # Удаляем старые позиции
    for oi in list(order.items):
        db.delete(oi)
    db.flush()

    # 5. Новые товары
    new_products = _validate_products_and_stock(db, items_data)
    new_items = _build_order_items(order, items_data, new_products)
    for ni in new_items:
        db.add(ni)
    for i, p in enumerate(new_products):
        p.stock -= items_data[i]["quantity"]

    # 6. Пересчёт
    total = _calc_total(new_items)
    order.total_amount = total
    order.discount_amount = Decimal("0")

    if order.promo_code_id:
        promo = db.query(PromoCode).filter(PromoCode.id == order.promo_code_id).first()
        if promo and _is_promo_applicable(promo) and total >= promo.min_order_amount:
            discount = _calc_discount(promo, total)
            order.discount_amount = discount
            order.total_amount = total - discount
        elif promo:
            promo.current_uses = max(0, promo.current_uses - 1)
            order.promo_code_id = None
            order.discount_amount = Decimal("0")

    # 7. Запись операции
    db.add(UserOperation(user_id=order.user_id, operation_type=OperationType.UPDATE_ORDER))
    db.commit()
    db.refresh(order)
    return order


def cancel_order(db: Session, order_id: int, user_id: int, role: str) -> Order:
    order = _get_order(db, order_id)

    # 1. Проверка владельца
    if role != "ADMIN" and order.user_id != user_id:
        raise BusinessException(ErrorCode.ORDER_OWNERSHIP_VIOLATION, "Order belongs to another user")

    # 2. Допустимые статусы
    if order.status not in (OrderStatus.CREATED, OrderStatus.PAYMENT_PENDING):
        raise BusinessException(ErrorCode.INVALID_STATE_TRANSITION,
                                f"Cancel only from CREATED/PAYMENT_PENDING, current: {order.status.value}")

    # 3. Возврат остатков
    for oi in order.items:
        product = db.query(Product).filter(Product.id == oi.product_id).first()
        if product:
            product.stock += oi.quantity

    # 4. Возврат промокода
    if order.promo_code_id:
        promo = db.query(PromoCode).filter(PromoCode.id == order.promo_code_id).first()
        if promo:
            promo.current_uses = max(0, promo.current_uses - 1)

    order.status = OrderStatus.CANCELED
    db.commit()
    db.refresh(order)
    return order


def get_order(db: Session, order_id: int, user_id: int, role: str) -> Order:
    order = _get_order(db, order_id)
    if role != "ADMIN" and order.user_id != user_id:
        raise BusinessException(ErrorCode.ORDER_OWNERSHIP_VIOLATION, "Access denied to this order")
    return order


# Приватные

def _get_order(db: Session, order_id: int) -> Order:
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise BusinessException(ErrorCode.ORDER_NOT_FOUND, f"Order not found: {order_id}")
    return order


def _check_rate_limit(db: Session, user_id: int, op_type: OperationType) -> None:
    last_op = (
        db.query(UserOperation)
        .filter(UserOperation.user_id == user_id, UserOperation.operation_type == op_type)
        .order_by(UserOperation.created_at.desc())
        .first()
    )
    if last_op:
        elapsed = (datetime.now(timezone.utc) - last_op.created_at).total_seconds() / 60
        if elapsed < settings.order_rate_limit_minutes:
            raise BusinessException(ErrorCode.ORDER_LIMIT_EXCEEDED,
                                    "Please wait before creating/updating another order")


def _validate_products_and_stock(db: Session, items_data: list[dict]) -> list[Product]:
    products = []
    insufficient = []
    for item in items_data:
        product = db.query(Product).filter(Product.id == item["product_id"]).first()
        if not product:
            raise BusinessException(ErrorCode.PRODUCT_NOT_FOUND,
                                    f"Product not found: {item['product_id']}")
        if product.status != ProductStatus.ACTIVE:
            raise BusinessException(ErrorCode.PRODUCT_INACTIVE,
                                    f"Product is not active: {item['product_id']}")
        if product.stock < item["quantity"]:
            insufficient.append({
                "product_id": product.id,
                "requested": item["quantity"],
                "available": product.stock,
            })
        products.append(product)

    if insufficient:
        raise BusinessException(ErrorCode.INSUFFICIENT_STOCK,
                                "Insufficient stock for some products",
                                {"items": insufficient})
    return products


def _build_order_items(order: Order, items_data: list[dict],
                       products: list[Product]) -> list[OrderItem]:
    return [
        OrderItem(
            order_id=order.id,
            product_id=products[i].id,
            quantity=items_data[i]["quantity"],
            price_at_order=products[i].price,
        )
        for i in range(len(items_data))
    ]


def _calc_total(items: list[OrderItem]) -> Decimal:
    return sum(
        item.price_at_order * Decimal(str(item.quantity))
        for item in items
    )


def _validate_promo_code(db: Session, code: str, total: Decimal) -> PromoCode:
    promo = db.query(PromoCode).filter(PromoCode.code == code).first()
    if not promo or not _is_promo_applicable(promo):
        raise BusinessException(ErrorCode.PROMO_CODE_INVALID,
                                "Promo code not found, expired, exhausted or inactive")
    if total < promo.min_order_amount:
        raise BusinessException(ErrorCode.PROMO_CODE_MIN_AMOUNT,
                                "Order amount below minimum for this promo code")
    return promo


def _is_promo_applicable(promo: PromoCode) -> bool:
    now = datetime.now(timezone.utc)
    return (
        promo.active
        and promo.current_uses < promo.max_uses
        and promo.valid_from <= now <= promo.valid_until
    )


def _calc_discount(promo: PromoCode, total: Decimal) -> Decimal:
    if promo.discount_type == DiscountType.PERCENTAGE:
        discount = (total * promo.discount_value / 100).quantize(Decimal("0.01"), ROUND_HALF_UP)
        max_discount = (total * Decimal("0.70")).quantize(Decimal("0.01"), ROUND_HALF_UP)
        return min(discount, max_discount)
    else:
        return min(promo.discount_value, total)