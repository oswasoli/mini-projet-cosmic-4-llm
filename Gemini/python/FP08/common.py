import logging
import os
from functools import wraps
from typing import Any, Callable, Dict, Optional, Tuple

import jwt
from flask import jsonify, request

JWT_SECRET = os.environ.get("JWT_SECRET", "change-me-in-production")
JWT_ALGORITHM = os.environ.get("JWT_ALGORITHM", "HS256")


def configure_logging() -> logging.Logger:
    logger = logging.getLogger("fp08_conversations")
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s - %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


logger = configure_logging()


def log_success(action: str, user_id: str, details: str = "") -> None:
    msg = f"{action} succeeded | user_id={user_id}"
    if details:
        msg += f" | {details}"
    logger.info(msg)


def log_failure(action: str, cause: str, user_id: Optional[str] = None) -> None:
    uid = user_id or "unknown"
    logger.warning(f"{action} failed | user_id={uid} | cause={cause}")


def log_unexpected_error(action: str, exc: Exception, user_id: Optional[str] = None) -> None:
    uid = user_id or "unknown"
    logger.exception(f"{action} unexpected error | user_id={uid} | error={exc}")


def extract_bearer_token() -> Optional[str]:
    auth_header = request.headers.get("Authorization", "")
    parts = auth_header.split()
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        return None
    return parts[1].strip()


def decode_token(token: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload, None
    except jwt.ExpiredSignatureError:
        return None, "Token expired"
    except jwt.InvalidTokenError as exc:
        return None, f"Invalid token: {exc}"


def validate_user_id(raw_user_id: Any) -> Optional[str]:
    if not isinstance(raw_user_id, str):
        return None
    cleaned = raw_user_id.strip()
    return cleaned if cleaned else None


def require_auth(fn: Callable) -> Callable:
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any):
        token = extract_bearer_token()
        if not token:
            log_failure("GET /conversations", "Authentication required")
            return jsonify({"error": "Authentication required"}), 401

        payload, token_err = decode_token(token)
        if token_err or not payload:
            log_failure("GET /conversations", token_err or "Authentication required")
            return jsonify({"error": "Authentication required"}), 401

        user_id = validate_user_id(payload.get("sub") or payload.get("user_id"))
        if not user_id:
            log_failure("GET /conversations", "Missing or invalid user identity in token")
            return jsonify({"error": "Authentication required"}), 401

        request.current_user_id = user_id  # type: ignore[attr-defined]
        return fn(*args, **kwargs)

    return wrapper
