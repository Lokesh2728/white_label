from datetime import datetime, timedelta, timezone
from functools import wraps
import logging
from typing import Any, Dict, Optional
from flask import current_app, g, jsonify, redirect, request
import jwt
from app.models.admin import AdminUser
from app.models.base import db

logger = logging.getLogger(__name__)


def get_jwt_secret() -> str:
    """Retrieve secret key from Flask current_app config or default fallback."""
    return current_app.config.get("JWT_SECRET_KEY", current_app.config.get("SECRET_KEY", "secret-key"))


def get_jwt_expiration_hours() -> int:
    """Retrieve expiration duration in hours."""
    return int(current_app.config.get("JWT_EXPIRATION_HOURS", 24))


def generate_token(admin: AdminUser, expires_hours: Optional[int] = None) -> str:
    """Generate a signed JWT token containing admin identity and role claims."""
    if expires_hours is None:
        expires_hours = get_jwt_expiration_hours()

    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(admin.id),
        "username": admin.username,
        "role": admin.role,
        "iat": now,
        "exp": now + timedelta(hours=expires_hours),
    }

    token = jwt.encode(payload, get_jwt_secret(), algorithm="HS256")
    return token if isinstance(token, str) else token.decode("utf-8")


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and validate a JWT token, handling expiration and invalid signatures."""
    if not token:
        return None
    try:
        payload = jwt.decode(token, get_jwt_secret(), algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        logger.info("JWT authentication failed: Token expired")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning(f"JWT authentication failed: Invalid token ({e})")
        return None
    except Exception as e:
        logger.error(f"Unexpected error decoding JWT: {e}")
        return None


def extract_token_from_request() -> Optional[str]:
    """
    Extract token from:
    1. HTTP Authorization header: 'Bearer <token>'
    2. HTTP cookie: 'access_token'
    3. Query parameter: '?token=<token>' (fallback for downloads/previews)
    """
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        parts = auth_header.split(" ", 1)
        if len(parts) == 2 and parts[1].strip():
            return parts[1].strip()

    cookie_token = request.cookies.get("access_token")
    if cookie_token:
        return cookie_token.strip()

    query_token = request.args.get("token")
    if query_token:
        return query_token.strip()

    return None


def get_current_admin() -> Optional[AdminUser]:
    """Retrieve current authenticated admin for the active request."""
    if hasattr(request, "_current_admin_cached"):
        return getattr(request, "_current_admin_cached")

    token = extract_token_from_request()
    if not token:
        return None

    payload = decode_token(token)
    if not payload or "sub" not in payload:
        return None

    try:
        admin_id = int(payload["sub"])
        admin = AdminUser.query.filter_by(id=admin_id, is_active=True).first()
        if admin:
            request._current_admin_cached = admin  # type: ignore[attr-defined]
            return admin
    except Exception as e:
        logger.warning(f"Failed to fetch admin user from token claim: {e}")

    return None


def jwt_required(f):
    """
    Decorator requiring valid JWT token for route access.
    API routes return 401 JSON.
    Browser page routes redirect to /login.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # In automated test mode, allow bypass only when AUTH_REQUIRED is explicitly False
        if current_app.config.get("TESTING") and not current_app.config.get("AUTH_REQUIRED", True):
            admin = AdminUser.query.filter_by(role="superadmin").first()
            if admin:
                request.current_admin = admin  # type: ignore[attr-defined]
            return f(*args, **kwargs)

        admin = get_current_admin()
        if not admin:
            is_html_request = (
                request.path in {"/", "/dashboard"}
                or ("text/html" in request.headers.get("Accept", "") and not request.path.startswith("/api/"))
            )
            if is_html_request:
                return redirect("/login")

            return jsonify({
                "ok": False,
                "error": "Authentication required. Please provide a valid Bearer token.",
            }), 401

        request.current_admin = admin  # type: ignore[attr-defined]
        return f(*args, **kwargs)

    return decorated_function


def superadmin_required(f):
    """
    Decorator requiring authenticated user to possess 'superadmin' role.
    Returns 403 Forbidden if user is authenticated but lacks superadmin status.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # In automated test mode, allow bypass only when AUTH_REQUIRED is explicitly False
        if current_app.config.get("TESTING") and not current_app.config.get("AUTH_REQUIRED", True):
            admin = AdminUser.query.filter_by(role="superadmin").first()
            if admin:
                request.current_admin = admin  # type: ignore[attr-defined]
            return f(*args, **kwargs)

        admin = get_current_admin()
        if not admin:
            return jsonify({
                "ok": False,
                "error": "Authentication required.",
            }), 401

        if admin.role != "superadmin":
            return jsonify({
                "ok": False,
                "error": "Forbidden: Superadmin privileges required.",
            }), 403

        request.current_admin = admin  # type: ignore[attr-defined]
        return f(*args, **kwargs)

    return decorated_function
