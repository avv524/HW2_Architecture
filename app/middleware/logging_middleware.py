import json
import time
import uuid
import logging

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("api.access")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    BODY_METHODS = {"POST", "PUT", "DELETE"}

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = str(uuid.uuid4())
        start = time.monotonic()

        body_text = None
        if request.method in self.BODY_METHODS:
            raw = await request.body()
            body_text = self._mask_sensitive(raw.decode("utf-8", errors="replace"))

        response = await call_next(request)
        duration_ms = int((time.monotonic() - start) * 1000)
        response.headers["X-Request-Id"] = request_id

        user_id = None
        try:
            from jose import jwt
            from app.config import settings
            auth_header = request.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                payload = jwt.decode(auth_header[7:], settings.jwt_secret, algorithms=["HS256"])
                user_id = payload.get("user_id")
        except Exception:
            pass

        logger.info(json.dumps({
            "request_id":  request_id,
            "method":      request.method,
            "endpoint":    request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
            "user_id":     user_id,
            "timestamp":   time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "request_body": body_text,
        }))
        return response

    @staticmethod
    def _mask_sensitive(body: str) -> str:
        import re
        return re.sub(r'"password"\s*:\s*"[^"]*"', '"password":"***"', body)