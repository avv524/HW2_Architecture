from decimal import Decimal
from sqlalchemy.orm import Session

from app.models.entities import PromoCode, DiscountType


def create_promo_code(db: Session, data: dict) -> PromoCode:
    promo = PromoCode(
        code=data["code"],
        discount_type=DiscountType(data["discount_type"]),
        discount_value=Decimal(str(data["discount_value"])),
        min_order_amount=Decimal(str(data.get("min_order_amount", 0))),
        max_uses=data["max_uses"],
        current_uses=0,
        valid_from=data["valid_from"],
        valid_until=data["valid_until"],
        active=data.get("active", True),
    )
    db.add(promo)
    db.commit()
    db.refresh(promo)
    return promo