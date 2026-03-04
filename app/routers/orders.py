from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.security.dependencies import get_current_user, require_roles
from app.services import order_service
from generated.models import OrderCreate, OrderUpdate, OrderResponse

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("", response_model=OrderResponse, status_code=201)
def create_order(
    body: OrderCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("USER", "ADMIN")),
):
    items_data = [i.model_dump() for i in body.items]
    return order_service.create_order(
        db, current_user["user_id"], items_data, body.promo_code
    )


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("USER", "ADMIN")),
):
    return order_service.get_order(
        db, order_id, current_user["user_id"], current_user["role"]
    )


@router.put("/{order_id}", response_model=OrderResponse)
def update_order(
    order_id: int,
    body: OrderUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("USER", "ADMIN")),
):
    items_data = [i.model_dump() for i in body.items]
    return order_service.update_order(
        db, order_id, current_user["user_id"], current_user["role"], items_data
    )


@router.post("/{order_id}/cancel", response_model=OrderResponse)
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("USER", "ADMIN")),
):
    return order_service.cancel_order(
        db, order_id, current_user["user_id"], current_user["role"]
    )