from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.security.dependencies import require_roles
from app.services import promo_service
from generated.models import PromoCodeCreate, PromoCodeResponse

router = APIRouter(prefix="/promo-codes", tags=["PromoCodes"])


@router.post("", response_model=PromoCodeResponse, status_code=201)
def create_promo_code(
    body: PromoCodeCreate,
    db: Session = Depends(get_db),
    _: dict = Depends(require_roles("SELLER", "ADMIN")),
):
    return promo_service.create_promo_code(db, body.model_dump(mode="json"))