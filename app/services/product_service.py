from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.exceptions.errors import BusinessException, ErrorCode
from app.models.entities import Product, ProductStatus


def create_product(db: Session, data: dict, seller_id: int) -> Product:
    product = Product(
        name=data["name"],
        description=data.get("description"),
        price=Decimal(str(data["price"])),
        stock=data["stock"],
        category=data["category"],
        status=data["status"],
        seller_id=seller_id,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def get_product(db: Session, product_id: int) -> Product:
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise BusinessException(ErrorCode.PRODUCT_NOT_FOUND, f"Product not found: {product_id}")
    return p


def list_products(db: Session, page: int, size: int,
                  status: str | None, category: str | None) -> dict:
    q = db.query(Product)
    if status:
        q = q.filter(Product.status == ProductStatus(status))
    if category:
        q = q.filter(Product.category == category)
    total = q.count()
    items = q.offset(page * size).limit(size).all()
    return {"content": items, "totalElements": total, "page": page, "size": size}


def update_product(db: Session, product_id: int, data: dict, current_user: dict) -> Product:
    product = get_product(db, product_id)
    _check_ownership(product, current_user)
    for field, value in data.items():
        if value is not None:
            setattr(product, field, value)
    if "status" in data and data["status"] is not None:
        product.status = ProductStatus(data["status"])
    db.commit()
    db.refresh(product)
    return product


def archive_product(db: Session, product_id: int, current_user: dict) -> None:
    product = get_product(db, product_id)
    _check_ownership(product, current_user)
    product.status = ProductStatus.ARCHIVED
    db.commit()


def _check_ownership(product: Product, current_user: dict) -> None:
    if current_user["role"] == "ADMIN":
        return
    if product.seller_id != current_user["user_id"]:
        raise BusinessException(ErrorCode.ACCESS_DENIED, "Product belongs to another seller")