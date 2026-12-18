import logging
from flask import Blueprint, jsonify, render_template, request, make_response, redirect
from app.auth.service import (
    decode_token,
    extract_token_from_request,
    generate_token,
    get_current_admin,
    jwt_required,
    superadmin_required,
)
from app.models.admin import AdminUser
from app.models.base import db, utc_now

logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET"])
def login_page():
    """Render the dark theme modern login page. If already authenticated, redirect to dashboard."""
    token = extract_token_from_request()
    if token and decode_token(token):
        return redirect("/")
    return render_template("login.html")


@auth_bp.route("/api/auth/login", methods=["POST"])
def api_login():
    """
    Authenticate administrator credentials and return signed JWT token.
    Also sets an HttpOnly access_token cookie for direct browser access.
    """
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = (data.get("password") or "").strip()

    if not username or not password:
        return jsonify({"ok": False, "error": "Username and password are required."}), 400

    admin = AdminUser.query.filter_by(username=username).first()
    if not admin or not admin.check_password(password):
        return jsonify({"ok": False, "error": "Invalid username or password."}), 401

    if not admin.is_active:
        return jsonify({"ok": False, "error": "This administrator account is disabled."}), 403

    admin.last_login_at = utc_now()
    db.session.commit()

    token = generate_token(admin)
    logger.info(f"Admin '{admin.username}' ({admin.role}) logged in successfully.")

    res = make_response(
        jsonify({
            "ok": True,
            "message": "Login successful",
            "token": token,
            "user": admin.to_dict(),
        }),
        200,
    )

    # Set cookie for direct dashboard page loads
    res.set_cookie(
        "access_token",
        token,
        httponly=True,
        samesite="Lax",
        max_age=3600 * 24,
    )
    return res


@auth_bp.route("/api/auth/logout", methods=["POST"])
def api_logout():
    """Log out current user by clearing the access_token cookie."""
    res = make_response(
        jsonify({"ok": True, "message": "Successfully logged out."}),
        200,
    )
    res.set_cookie("access_token", "", expires=0)
    return res


@auth_bp.route("/api/auth/me", methods=["GET"])
@jwt_required
def api_me():
    """Return currently authenticated administrator details."""
    admin = getattr(request, "current_admin", None) or get_current_admin()
    if not admin:
        return jsonify({"ok": False, "error": "Not authenticated."}), 401
    return jsonify({"ok": True, "user": admin.to_dict()}), 200


@auth_bp.route("/api/auth/change-password", methods=["POST"])
@jwt_required
def api_change_password():
    """Allow current admin to change their own password."""
    admin = getattr(request, "current_admin", None) or get_current_admin()
    if not admin:
        return jsonify({"ok": False, "error": "Not authenticated."}), 401

    data = request.get_json(silent=True) or {}
    current_password = data.get("current_password", "").strip()
    new_password = data.get("new_password", "").strip()

    if not current_password or not new_password:
        return jsonify({"ok": False, "error": "Current and new password are required."}), 400

    if not admin.check_password(current_password):
        return jsonify({"ok": False, "error": "Current password is incorrect."}), 400

    if len(new_password) < 6:
        return jsonify({"ok": False, "error": "New password must be at least 6 characters."}), 400

    admin.set_password(new_password)
    db.session.commit()
    logger.info(f"Password updated successfully for admin '{admin.username}'.")
    return jsonify({"ok": True, "message": "Password updated successfully."}), 200


# ----------------------------------------------------------------------------
# Superadmin Account Management Endpoints
# ----------------------------------------------------------------------------

@auth_bp.route("/api/admin/users", methods=["GET"])
@superadmin_required
def api_list_admins():
    """List all administrator accounts (superadmin only)."""
    admins = AdminUser.query.order_by(AdminUser.created_at.asc()).all()
    return jsonify({"ok": True, "users": [a.to_dict() for a in admins]}), 200


@auth_bp.route("/api/admin/users", methods=["POST"])
@superadmin_required
def api_create_admin():
    """Create a new administrator account (superadmin only)."""
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = (data.get("password") or "").strip()
    role = (data.get("role") or "admin").strip().lower()

    if not username or not password:
        return jsonify({"ok": False, "error": "Username and password are required."}), 400

    if role not in {"admin", "superadmin"}:
        return jsonify({"ok": False, "error": "Role must be 'admin' or 'superadmin'."}), 400

    if len(password) < 6:
        return jsonify({"ok": False, "error": "Password must be at least 6 characters."}), 400

    existing = AdminUser.query.filter_by(username=username).first()
    if existing:
        return jsonify({"ok": False, "error": f"An admin account with username '{username}' already exists."}), 400

    new_admin = AdminUser(username=username, role=role, is_active=True)
    new_admin.set_password(password)
    db.session.add(new_admin)
    db.session.commit()

    logger.info(f"New {role} account '{username}' created by {request.current_admin.username}.")
    return jsonify({"ok": True, "user": new_admin.to_dict()}), 201


@auth_bp.route("/api/admin/users/<int:user_id>", methods=["DELETE"])
@superadmin_required
def api_delete_admin(user_id: int):
    """Delete an administrator account (cannot delete own account)."""
    current_admin = getattr(request, "current_admin", None)
    if current_admin and current_admin.id == user_id:
        return jsonify({"ok": False, "error": "You cannot delete your own superadmin account."}), 400

    target = AdminUser.query.get(user_id)
    if not target:
        return jsonify({"ok": False, "error": "Admin user not found."}), 404

    username = target.username
    db.session.delete(target)
    db.session.commit()
    logger.info(f"Admin account '{username}' (id={user_id}) deleted by {current_admin.username}.")
    return jsonify({"ok": True, "message": f"Admin '{username}' deleted successfully."}), 200
