from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.security.dependencies import get_current_user, require_roles
from app.services import product_service
from generated.models import (
    ProductCreate, ProductUpdate, ProductResponse, ProductPage, ProductStatus
)

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("", response_model=ProductPage)
def list_products(
    page: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
    status: Optional[ProductStatus] = Query(default=None),
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    result = product_service.list_products(
        db, page, size, status.value if status else None, category
    )
    return result


@router.post("", response_model=ProductResponse, status_code=201)
def create_product(
    body: ProductCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("SELLER", "ADMIN")),
):
    return product_service.create_product(db, body.model_dump(mode="json"), current_user["user_id"])


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    return product_service.get_product(db, product_id)


@router.put("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    body: ProductUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("SELLER", "ADMIN")),
):
    return product_service.update_product(
        db, product_id, body.model_dump(exclude_none=True, mode="json"), current_user
    )


@router.delete("/{product_id}", status_code=204)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("SELLER", "ADMIN")),
):
    product_service.archive_product(db, product_id, current_user)