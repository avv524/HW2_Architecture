import logging
import sys

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app.exceptions.errors import BusinessException
from app.exceptions.handlers import business_exception_handler, validation_exception_handler
from app.middleware.logging_middleware import RequestLoggingMiddleware
from app.routers import auth, products, orders, promo_codes

#  JSON-логирование 
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(logging.Formatter("%(message)s"))
logging.getLogger("api.access").addHandler(handler)
logging.getLogger("api.access").setLevel(logging.INFO)

#  FastAPI app 
app = FastAPI(
    title="Marketplace API",
    version="1.0.0",
    openapi_url="/openapi.json",
)

#  Middleware 
app.add_middleware(RequestLoggingMiddleware)

#  Exception handlers 
app.add_exception_handler(BusinessException, business_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)

#  Routers
app.include_router(auth.router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(promo_codes.router)


@app.get("/health")
def health():
    return {"status": "ok"}