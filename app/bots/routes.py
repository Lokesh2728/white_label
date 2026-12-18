import logging
from flask import Blueprint, current_app, jsonify, request
from app.auth.service import jwt_required
from app.bots.service import BotManagerService
from app.models.bot_account import BotAccount

logger = logging.getLogger(__name__)

bots_bp = Blueprint("bots", __name__)


def get_bot_service() -> BotManagerService:
    """Helper to instantiate BotManagerService wired to app's active telegram_service."""
    telegram_service = getattr(current_app, "telegram_service", None)
    return BotManagerService(telegram_service=telegram_service)


@bots_bp.route("/api/bots", methods=["GET"])
@jwt_required
def list_bots_api():
    """List all registered Telegram bot configurations (with masked tokens)."""
    service = get_bot_service()
    bots = service.list_bots()
    return jsonify({
        "ok": True,
        "bots": [b.to_dict(mask_token=True) for b in bots],
        "active_bot_id": next((b.id for b in bots if b.is_active), None),
    }), 200


@bots_bp.route("/api/bots", methods=["POST"])
@jwt_required
def create_bot_api():
    """Add a new Telegram bot configuration and verify its token."""
    data = request.get_json(silent=True) or {}
    name = str(data.get("name") or "").strip()
    bot_token = str(data.get("bot_token") or "").strip()
    is_active = bool(data.get("is_active", False))

    if not name or not bot_token:
        return jsonify({"ok": False, "error": "Bot name and token are required."}), 400

    service = get_bot_service()
    # In test mode without network, verify=False if current_app.config['TESTING']
    verify = not (current_app.config.get("TESTING") and not current_app.config.get("VERIFY_BOT_TOKEN_IN_TESTS", False))

    success, result = service.create_bot(name=name, bot_token=bot_token, is_active=is_active, verify=verify)
    if not success:
        return jsonify({"ok": False, "error": str(result)}), 400

    return jsonify({"ok": True, "bot": result.to_dict(mask_token=False)}), 201


@bots_bp.route("/api/bots/<int:bot_id>", methods=["GET"])
@jwt_required
def get_bot_api(bot_id: int):
    """Retrieve details for a single bot (including raw token for editing)."""
    service = get_bot_service()
    bot = service.get_bot(bot_id)
    if not bot:
        return jsonify({"ok": False, "error": "Bot not found"}), 404

    return jsonify({"ok": True, "bot": bot.to_dict(mask_token=False)}), 200


@bots_bp.route("/api/bots/<int:bot_id>", methods=["PUT", "POST"])
@bots_bp.route("/api/bots/<int:bot_id>/update", methods=["POST"])
@jwt_required
def update_bot_api(bot_id: int):
    """Update bot configuration (name or token)."""
    data = request.get_json(silent=True) or {}
    name = data.get("name")
    bot_token = data.get("bot_token")

    service = get_bot_service()
    verify = not (current_app.config.get("TESTING") and not current_app.config.get("VERIFY_BOT_TOKEN_IN_TESTS", False))

    success, result = service.update_bot(bot_id=bot_id, name=name, bot_token=bot_token, verify=verify)
    if not success:
        return jsonify({"ok": False, "error": str(result)}), 400

    return jsonify({"ok": True, "bot": result.to_dict(mask_token=False)}), 200


@bots_bp.route("/api/bots/<int:bot_id>/activate", methods=["POST"])
@jwt_required
def activate_bot_api(bot_id: int):
    """
    Switch active bot. Deactivates all other bots and updates TelegramService in real-time.
    """
    service = get_bot_service()
    # In test mode without network, bypass live Telegram verification unless explicitly requested
    if current_app.config.get("TESTING") and not current_app.config.get("VERIFY_BOT_TOKEN_IN_TESTS", False):
        activated = BotAccount.activate(bot_id)
        if not activated:
            return jsonify({"ok": False, "error": "Bot not found"}), 404
        if service.telegram_service:
            service.telegram_service.set_token(activated.bot_token)
        return jsonify({"ok": True, "bot": activated.to_dict(mask_token=False)}), 200

    success, result = service.activate_bot(bot_id)
    if not success:
        return jsonify({"ok": False, "error": str(result)}), 400

    return jsonify({"ok": True, "bot": result.to_dict(mask_token=False)}), 200


@bots_bp.route("/api/bots/<int:bot_id>/toggle", methods=["POST"])
@jwt_required
def toggle_bot_api(bot_id: int):
    """
    Toggle bot active state. If currently inactive, activates it (and deactivates others).
    """
    service = get_bot_service()
    bot = service.get_bot(bot_id)
    if not bot:
        return jsonify({"ok": False, "error": "Bot not found"}), 404

    if not bot.is_active:
        return activate_bot_api(bot_id)
    else:
        return jsonify({
            "ok": False,
            "error": "This is already the active bot. To deactivate it, activate another bot.",
        }), 400


@bots_bp.route("/api/bots/<int:bot_id>", methods=["DELETE", "POST"])
@bots_bp.route("/api/bots/<int:bot_id>/delete", methods=["DELETE", "POST"])
@jwt_required
def delete_bot_api(bot_id: int):
    """Delete a bot configuration."""
    service = get_bot_service()
    success, result = service.delete_bot(bot_id)
    if not success:
        return jsonify({"ok": False, "error": str(result)}), 400

    return jsonify({"ok": True, "message": str(result)}), 200


@bots_bp.route("/api/bots/test-token", methods=["POST"])
@jwt_required
def test_bot_token_api():
    """Verify any bot token with Telegram API before saving."""
    data = request.get_json(silent=True) or {}
    bot_token = str(data.get("bot_token") or "").strip()
    if not bot_token:
        return jsonify({"ok": False, "error": "Bot token is required."}), 400

    service = get_bot_service()
    valid, info = service.verify_token(bot_token)
    if not valid:
        return jsonify({"ok": False, "error": info.get("error", "Invalid bot token.")}), 400

    return jsonify({"ok": True, "info": info}), 200
