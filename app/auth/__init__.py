"""
Authentication and Authorization package.
Exports JWT security utilities, role-based decorators, and authentication blueprint.
"""

from app.auth.routes import auth_bp
from app.auth.service import (
    decode_token,
    extract_token_from_request,
    generate_token,
    get_current_admin,
    jwt_required,
    superadmin_required,
)

__all__ = [
    "auth_bp",
    "generate_token",
    "decode_token",
    "extract_token_from_request",
    "get_current_admin",
    "jwt_required",
    "superadmin_required",
]
