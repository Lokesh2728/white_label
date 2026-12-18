import json
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock
import pytest
from app import create_app
from app.config import TestConfig
from app.models import (
    BotUser,
    CampaignMessage,
    FollowupJob,
    MenuButton,
    db,
)


@pytest.fixture
def app_instance():
    """Create test application configured with an in-memory database."""
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app_instance):
    return app_instance.test_client()


def test_seed_data_loaded(app_instance):
    """Verify default 2-message sequence and 3 dynamic menu buttons are seeded."""
    with app_instance.app_context():
        msgs = CampaignMessage.query.order_by(CampaignMessage.step_number.asc()).all()
        assert len(msgs) == 2
        assert msgs[0].step_number == 1
        assert "Welcome to Your White Label Trading Platform" in msgs[0].message_text
        assert "https://demo2-d.netlify.app" in msgs[0].message_text
        assert msgs[0].delay_minutes == 0

        assert msgs[1].step_number == 2
        assert "Affordable Pricing Plans" in msgs[1].message_text
        assert "₹35,000 / Month" in msgs[1].message_text
        assert "₹1,00,000 for 9 Months" in msgs[1].message_text
        assert msgs[1].delay_minutes == 2

        buttons = MenuButton.query.filter_by(enabled=True).all()
        assert len(buttons) >= 2
        btn_texts = [b.text for b in buttons]
        assert "💰 Pricing Plans" in btn_texts
        assert "📞 Connect With Team" in btn_texts


def test_start_captures_lead_silently_and_schedules_pricing(app_instance):
    """
    Test user sending /start:
    1. Silent lead capture (no phone prompt).
    2. Message 1 (Demos) delivered immediately.
    3. Persistent bottom reply keyboard attached.
    4. Message 2 (Pricing) scheduled for 2 minutes later.
    """
    app_instance.telegram_service.send_message = MagicMock(return_value=True)

    with app_instance.app_context():
        start_update = {
            "update_id": 1001,
            "message": {
                "message_id": 50,
                "from": {
                    "id": 987654321,
                    "first_name": "Rohan",
                    "last_name": "Sharma",
                    "username": "rohan_trader",
                },
                "chat": {"id": 987654321, "type": "private"},
                "text": "/start",
            },
        }

        handled = app_instance.bot_logic.handle_update(start_update)
        assert handled is True

        # Check lead captured silently
        lead = db.session.get(BotUser, 987654321)
        assert lead is not None
        assert lead.first_name == "Rohan"
        assert lead.username == "rohan_trader"
        assert lead.is_opted_out is False

        # Check Message 1 was sent immediately with inline keyboard attached to message
        app_instance.telegram_service.send_message.assert_called()
        call_args = app_instance.telegram_service.send_message.call_args[1]
        assert "Welcome to Your White Label Trading Platform" in call_args["text"]
        assert "https://demo2-d.netlify.app" in call_args["text"]
        assert call_args["reply_markup"] is not None
        assert "inline_keyboard" in call_args["reply_markup"]

        # Check Message 2 is scheduled for 2 minutes later
        jobs = FollowupJob.query.filter_by(telegram_id=987654321).all()
        assert len(jobs) == 1
        assert jobs[0].step_number == 2
        assert jobs[0].status == "pending"


def test_followup_scheduler_delivers_pricing_message(app_instance):
    """Test scheduler processes due Message 2 follow-up."""
    app_instance.telegram_service.send_message = MagicMock(return_value=True)

    with app_instance.app_context():
        # Setup lead and due job
        lead = BotUser(telegram_id=111, chat_id=111, first_name="Amit", is_opted_out=False)
        db.session.add(lead)
        db.session.commit()

        msg2 = CampaignMessage.query.filter_by(step_number=2).first()
        past_time = datetime.now(timezone.utc) - timedelta(minutes=5)
        job = FollowupJob(
            telegram_id=111,
            step_number=2,
            message_id=msg2.id,
            scheduled_at=past_time,
            status="pending",
        )
        db.session.add(job)
        db.session.commit()

        res = app_instance.followup_service.process_due_jobs()
        assert res["sent"] == 1

        updated_job = db.session.get(FollowupJob, job.id)
        assert updated_job.status == "sent"

        # Check message content delivered
        call_args = app_instance.telegram_service.send_message.call_args
        sent_text = call_args.kwargs.get("text") or (call_args.args[1] if len(call_args.args) > 1 else "")
        reply_markup = call_args.kwargs.get("reply_markup") or (call_args.args[3] if len(call_args.args) > 3 else None)
        assert "Affordable Pricing Plans" in sent_text
        assert "₹35,000 / Month" in sent_text
        assert "₹1,00,000 for 9 Months" in sent_text


def test_dynamic_menu_button_response(app_instance):
    """Test user pressing persistent bottom menu buttons."""
    app_instance.telegram_service.send_message = MagicMock(return_value=True)

    with app_instance.app_context():
        # User taps '💰 Pricing Plans'
        update = {
            "update_id": 2001,
            "message": {
                "message_id": 55,
                "from": {"id": 222, "first_name": "Vikas"},
                "chat": {"id": 222, "type": "private"},
                "text": "💰 Pricing Plans",
            },
        }
        app_instance.bot_logic.handle_update(update)

        call_args = app_instance.telegram_service.send_message.call_args
        sent_text = call_args.kwargs.get("text") or (call_args.args[1] if len(call_args.args) > 1 else "")
        reply_markup = call_args.kwargs.get("reply_markup") or {}
        assert "Affordable Pricing Plans" in sent_text
        assert "inline_keyboard" in reply_markup


def test_user_opt_out_cancels_followups(app_instance):
    """Test /stop command cancels scheduled follow-ups."""
    with app_instance.app_context():
        lead = BotUser(telegram_id=333, chat_id=333, first_name="Karan", is_opted_out=False)
        db.session.add(lead)
        msg2 = CampaignMessage.query.filter_by(step_number=2).first()
        job = FollowupJob(
            telegram_id=333,
            step_number=2,
            message_id=msg2.id,
            scheduled_at=datetime.now(timezone.utc) + timedelta(minutes=2),
            status="pending",
        )
        db.session.add(job)
        db.session.commit()

        update = {
            "update_id": 3001,
            "message": {
                "message_id": 60,
                "from": {"id": 333, "first_name": "Karan"},
                "chat": {"id": 333, "type": "private"},
                "text": "/stop",
            },
        }
        app_instance.bot_logic.handle_update(update)

        assert lead.is_opted_out is True
        assert job.status == "cancelled"


def test_leads_api_and_export(client, app_instance):
    """Test administrative leads retrieval and CSV/JSON export."""
    with app_instance.app_context():
        u1 = BotUser(telegram_id=401, chat_id=401, first_name="Aarav", username="aarav_fx")
        u2 = BotUser(telegram_id=402, chat_id=402, first_name="Priya", username="priya_trade")
        db.session.add_all([u1, u2])
        db.session.commit()

    # Get leads API
    res = client.get("/api/leads")
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is True
    assert data["stats"]["total"] == 2

    # Export CSV
    res_csv = client.get("/api/leads/export?format=csv")
    assert res_csv.status_code == 200
    assert "Aarav" in res_csv.text
    assert "aarav_fx" in res_csv.text

    # Export JSON
    res_json = client.get("/api/leads/export?format=json")
    assert res_json.status_code == 200
    json_data = json.loads(res_json.text)
    assert len(json_data) == 2


def test_menu_buttons_admin_api(client, app_instance):
    """Test dynamic menu buttons CRUD APIs."""
    # List buttons
    res = client.get("/api/menu-buttons")
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is True
    assert len(data["buttons"]) >= 2

    # Add custom URL redirect button
    url_btn = {
        "text": "🔗 Live Demo Web",
        "type": "url",
        "url": "https://demo2-d.netlify.app",
        "value": "Check out our live web demo below:",
        "row": 1,
    }
    url_res = client.post("/api/menu-buttons", json=url_btn)
    assert url_res.status_code == 200
    created_url_btn = url_res.get_json()["button"]
    assert created_url_btn["type"] == "url"
    assert created_url_btn["url"] == "https://demo2-d.netlify.app"

    # Test user clicking the URL button in Telegram
    app_instance.telegram_service.send_message = MagicMock(return_value=True)
    with app_instance.app_context():
        btn_update = {
            "update_id": 9999,
            "message": {
                "message_id": 99,
                "from": {"id": 888111, "first_name": "Vikram"},
                "chat": {"id": 888111, "type": "private"},
                "text": "🔗 Live Demo Web",
            },
        }
        app_instance.bot_logic.handle_update(btn_update)
        call_kwargs = app_instance.telegram_service.send_message.call_args.kwargs
        assert "inline_keyboard" in call_kwargs.get("reply_markup", {})
        inline_rows = call_kwargs["reply_markup"]["inline_keyboard"]
        assert inline_rows[0][0]["url"] == "https://demo2-d.netlify.app"

    # Add a Single-Use button
    su_btn = {
        "text": "🎁 1-Time Gift Voucher",
        "type": "reply_text",
        "value": "Here is your unique one-time voucher: WELCOME100!",
        "is_single_use": True,
        "placement": "bottom_keyboard",
        "row": 1,
    }
    su_res = client.post("/api/menu-buttons", json=su_btn)
    assert su_res.status_code == 200
    assert su_res.get_json()["button"]["is_single_use"] is True

    # User 1 clicks for the first time -> allowed
    with app_instance.app_context():
        u1_click = {
            "update_id": 10001,
            "message": {
                "message_id": 101,
                "from": {"id": 777111, "first_name": "Karan"},
                "chat": {"id": 777111, "type": "private"},
                "text": "🎁 1-Time Gift Voucher",
            },
        }
        app_instance.bot_logic.handle_update(u1_click)
        last_kwargs = app_instance.telegram_service.send_message.call_args.kwargs
        assert "WELCOME100" in last_kwargs.get("text", "")

        # User 1 clicks second time -> disabled, NO response sent (completely silent)
        app_instance.telegram_service.send_message.reset_mock()
        u1_click_repeat = {
            "update_id": 10002,
            "message": {
                "message_id": 102,
                "from": {"id": 777111, "first_name": "Karan"},
                "chat": {"id": 777111, "type": "private"},
                "text": "🎁 1-Time Gift Voucher",
            },
        }
        app_instance.bot_logic.handle_update(u1_click_repeat)
        assert not app_instance.telegram_service.send_message.called

        # User 1 clicks the grey button -> disabled, NO response sent
        u1_click_grey = {
            "update_id": 10003,
            "message": {
                "message_id": 103,
                "from": {"id": 777111, "first_name": "Karan"},
                "chat": {"id": 777111, "type": "private"},
                "text": "▫️ 🎁 1-Time Gift Voucher",
            },
        }
        app_instance.bot_logic.handle_update(u1_click_grey)
        assert not app_instance.telegram_service.send_message.called

        # Verify keyboard for User 1 STILL HAS the button, but visible as light grey disabled (▫️)
        from app.services.keyboard_service import KeyboardService
        kb_user1 = KeyboardService.build_reply_keyboard(telegram_id=777111)
        all_btn_texts_u1 = [btn["text"] for row in kb_user1["keyboard"] for btn in row]
        assert any("1-Time Gift Voucher" in t and "▫️" in t for t in all_btn_texts_u1)

        # Verify keyboard for another user (who hasn't clicked yet) STILL has the normal active button!
        kb_user2 = KeyboardService.build_reply_keyboard(telegram_id=999222)
        all_btn_texts_u2 = [btn["text"] for row in kb_user2["keyboard"] for btn in row]
        assert "🎁 1-Time Gift Voucher" in all_btn_texts_u2
        assert not any("1-Time Gift Voucher" in t and "▫️" in t for t in all_btn_texts_u2)



def test_bot_accounts_crud_and_delete(client, app_instance):
    """Test bot account CRUD, updating, and deleting (including single remaining bot)."""
    # 1. Create a bot
    res = client.post("/api/bots", json={"name": "Primary Bot", "bot_token": "token123:ABC", "is_active": True})
    assert res.status_code == 201
    bot1 = res.get_json()["bot"]
    assert bot1["name"] == "Primary Bot"
    assert bot1["is_active"] is True

    # 2. Get bot details
    res = client.get(f"/api/bots/{bot1['id']}")
    assert res.status_code == 200
    assert res.get_json()["bot"]["bot_token"] == "token123:ABC"

    # 3. Update bot name
    res = client.put(f"/api/bots/{bot1['id']}", json={"name": "Updated Primary Bot"})
    assert res.status_code == 200
    assert res.get_json()["bot"]["name"] == "Updated Primary Bot"

    # 4. Add second bot
    res = client.post("/api/bots", json={"name": "Backup Bot", "bot_token": "token456:DEF", "is_active": False})
    assert res.status_code == 201
    bot2 = res.get_json()["bot"]

    # 5. Delete first bot (should auto-activate second bot)
    res = client.delete(f"/api/bots/{bot1['id']}")
    assert res.status_code == 200
    assert res.get_json()["ok"] is True

    # Check that bot2 is now active
    res = client.get(f"/api/bots/{bot2['id']}")
    assert res.status_code == 200
    assert res.get_json()["bot"]["is_active"] is True

    # 6. Delete sole remaining bot (should succeed and clear token without 400 error)
    res = client.delete(f"/api/bots/{bot2['id']}")
    assert res.status_code == 200
    assert res.get_json()["ok"] is True

    # Check bot list is empty
    res = client.get("/api/bots")
    assert res.status_code == 200
    assert len(res.get_json()["bots"]) == 0


def test_inline_single_use_button_flow(app_instance):
    """
    Test Option 1: Inline Message Button (Truly Disabled & Unclickable).
    1. Single-use inline button configured with placement='inline_message'.
    2. Click receives callback_query without user sending chat text.
    3. Bot answers callback, edits message reply markup to [ 🔒 ... (Disabled) ] with callback_data='noop'.
    4. Subsequent clicks send 'noop' and produce no action.
    5. Single-use button stays active for other users.
    """
    app_instance.telegram_service.answer_callback_query = MagicMock(return_value=True)
    app_instance.telegram_service.edit_message_reply_markup = MagicMock(return_value=True)
    app_instance.telegram_service.send_message = MagicMock(return_value=True)

    with app_instance.app_context():
        # Create single-use inline button
        btn = MenuButton(
            id="btn_inline_demo",
            text="⚡ Exclusive Live Demo",
            type="url",
            url="https://demo2-d.netlify.app",
            value="👉 Here is your private demo access:",
            is_single_use=True,
            placement="inline_message",
            row=0,
            sort_order=1,
            enabled=True,
        )
        db.session.add(btn)
        db.session.commit()

        from app.services.keyboard_service import KeyboardService

        # 1. Verify inline keyboard before click for User 888111
        kb_fresh = KeyboardService.build_inline_keyboard(telegram_id=888111)
        assert kb_fresh is not None
        assert "inline_keyboard" in kb_fresh
        all_fresh = [b for row in kb_fresh["inline_keyboard"] for b in row]
        first_btn = next(b for b in all_fresh if b.get("callback_data") == "btn:btn_inline_demo")
        assert first_btn["text"] == "⚡ Exclusive Live Demo"
        assert first_btn["callback_data"] == "btn:btn_inline_demo"

        # 2. Simulate User 888111 clicking the inline button for the first time
        cb_update_1 = {
            "update_id": 30001,
            "callback_query": {
                "id": "query_test_1",
                "from": {"id": 888111, "first_name": "Dev", "username": "dev_trader"},
                "message": {
                    "message_id": 777,
                    "chat": {"id": 888111, "type": "private"},
                    "reply_markup": {
                        "inline_keyboard": [
                            [{"text": "⚡ Exclusive Live Demo", "callback_data": "btn:btn_inline_demo"}]
                        ]
                    },
                },
                "data": "btn:btn_inline_demo",
            },
        }

        handled = app_instance.bot_logic.handle_update(cb_update_1)
        assert handled is True

        # Check callback acknowledged
        app_instance.telegram_service.answer_callback_query.assert_called_with("query_test_1")

        # Check button was permanently disabled on the message in-place
        app_instance.telegram_service.edit_message_reply_markup.assert_called_once()
        edit_args = app_instance.telegram_service.edit_message_reply_markup.call_args[1]
        assert edit_args["chat_id"] == 888111
        assert edit_args["message_id"] == 777
        new_markup = edit_args["reply_markup"]["inline_keyboard"][0][0]
        assert "(Disabled)" not in new_markup["text"]
        assert "(disabled)" not in new_markup["text"].lower()
        assert new_markup["callback_data"] == "noop"

        # Check response message with redirect URL was delivered
        app_instance.telegram_service.send_message.assert_called()
        send_args = app_instance.telegram_service.send_message.call_args[1]
        assert "private demo access" in send_args["text"]

        # 3. Simulate User 888111 clicking the disabled button (sends callback_data='noop')
        app_instance.telegram_service.send_message.reset_mock()
        cb_update_noop = {
            "update_id": 30002,
            "callback_query": {
                "id": "query_test_2",
                "from": {"id": 888111, "first_name": "Dev"},
                "message": {
                    "message_id": 777,
                    "chat": {"id": 888111, "type": "private"},
                },
                "data": "noop",
            },
        }

        handled_noop = app_instance.bot_logic.handle_update(cb_update_noop)
        assert handled_noop is True
        # Zero response messages sent!
        assert not app_instance.telegram_service.send_message.called
        app_instance.telegram_service.answer_callback_query.assert_called_with(
            "query_test_2",
            show_alert=False,
        )

        # 4. Verify inline keyboard for User 888111 renders locked
        kb_user1 = KeyboardService.build_inline_keyboard(telegram_id=888111)
        all_u1 = [b for row in kb_user1["inline_keyboard"] for b in row]
        btn_u1 = next(b for b in all_u1 if "⚡ Exclusive Live Demo" in b.get("text", ""))
        assert btn_u1["callback_data"] == "noop"

        # 5. Verify inline keyboard for User 999333 (has not clicked) remains active
        kb_user2 = KeyboardService.build_inline_keyboard(telegram_id=999333)
        all_u2 = [b for row in kb_user2["inline_keyboard"] for b in row]
        btn_u2 = next(b for b in all_u2 if b.get("callback_data") == "btn:btn_inline_demo")
        assert btn_u2["callback_data"] == "btn:btn_inline_demo"
        assert btn_u2["text"] == "⚡ Exclusive Live Demo"


def test_bot_profile_description_sync(client, app_instance):
    """Test getting and updating Telegram Bot description & short bio (setMyDescription)."""
    app_instance.telegram_service.get_my_description = MagicMock(return_value={"ok": True, "result": {"description": "Live Desc"}})
    app_instance.telegram_service.get_my_short_description = MagicMock(return_value={"ok": True, "result": {"short_description": "Live Short"}})
    app_instance.telegram_service.set_my_description = MagicMock(return_value={"ok": True, "result": True})
    app_instance.telegram_service.set_my_short_description = MagicMock(return_value={"ok": True, "result": True})

    # 1. GET /api/bot-profile
    res = client.get("/api/bot-profile")
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is True
    assert "description" in data
    assert data["telegram_live_description"] == "Live Desc"
    assert data["telegram_live_short_description"] == "Live Short"

    # 2. POST /api/bot-profile with updated description & short bio
    new_desc = "👋 Welcome to our White Label Trading Platform! Test our live demos now."
    new_short = "Launch your branded trading platform in minutes."
    res = client.post("/api/bot-profile", json={
        "description": new_desc,
        "short_description": new_short,
        "sync_telegram": True,
    })
    assert res.status_code == 200
    post_data = res.get_json()
    assert post_data["ok"] is True
    assert post_data["description"] == new_desc
    assert post_data["short_description"] == new_short

    # Check TelegramService methods called
    app_instance.telegram_service.set_my_description.assert_called_once_with(new_desc)
    app_instance.telegram_service.set_my_short_description.assert_called_once_with(new_short)

    # 3. Check clearing description via DELETE /api/bot-profile (removes "What can this bot do?" card on Telegram)
    app_instance.telegram_service.set_my_description.reset_mock()
    app_instance.telegram_service.set_my_short_description.reset_mock()
    res_clear = client.delete("/api/bot-profile")
    assert res_clear.status_code == 200
    app_instance.telegram_service.set_my_description.assert_called_once_with("")
    app_instance.telegram_service.set_my_short_description.assert_called_once_with("")


def test_pricing_button_cancels_followup_and_disables_button(client, app_instance):
    """Test clicking Pricing & Plans cancels pending step 2 follow-up and disables button without (Disabled) text."""
    from app.models import db, BotUser, FollowupJob, MenuButton
    from datetime import datetime, timezone

    with app_instance.app_context():
        # Ensure user exists
        user = BotUser(telegram_id=999888, chat_id=999888, username="testpricing", first_name="PriceTester", lead_status="lead")
        db.session.add(user)
        db.session.commit()

        # Create pending step 2 follow-up job (2-minute pricing reminder)
        job = FollowupJob(
            telegram_id=999888,
            step_number=2,
            scheduled_at=datetime.now(timezone.utc),
            status="pending",
        )
        db.session.add(job)
        db.session.commit()

        # Ensure btn_pricing button exists and is single-use
        pricing_btn = db.session.get(MenuButton, "btn_pricing")
        if not pricing_btn:
            pricing_btn = MenuButton(
                id="btn_pricing",
                text="💰 Pricing & Plans",
                type="custom",
                value="pricing_info",
                is_single_use=True,
                placement="inline_message",
                row=0,
                sort_order=1,
                enabled=True,
            )
            db.session.add(pricing_btn)
        else:
            pricing_btn.is_single_use = True
        db.session.commit()

        from unittest.mock import MagicMock
        app_instance.telegram_service.answer_callback_query = MagicMock(return_value=True)
        app_instance.telegram_service.edit_message_reply_markup = MagicMock(return_value=True)
        app_instance.telegram_service.send_message = MagicMock(return_value=True)

        # User clicks the inline Pricing & Plans button
        cb_update = {
            "update_id": 40001,
            "callback_query": {
                "id": "query_price_1",
                "from": {"id": 999888, "first_name": "PriceTester"},
                "message": {
                    "message_id": 888,
                    "chat": {"id": 999888, "type": "private"},
                    "reply_markup": {
                        "inline_keyboard": [
                            [{"text": "💰 Pricing & Plans", "callback_data": "btn:btn_pricing"}]
                        ]
                    },
                },
                "data": "btn:btn_pricing",
            },
        }

        handled = app_instance.bot_logic.handle_update(cb_update)
        assert handled is True

        # 1. Verify pending step 2 follow-up was cancelled
        refreshed_job = db.session.get(FollowupJob, job.id)
        assert refreshed_job.status == "cancelled"
        assert "pricing_already_viewed" in (refreshed_job.error_details or "")

        # 2. Verify button was disabled on the message with lock icon and NO '(Disabled)' text
        app_instance.telegram_service.edit_message_reply_markup.assert_called_once()
        edit_args = app_instance.telegram_service.edit_message_reply_markup.call_args[1]
        assert edit_args["chat_id"] == 999888
        assert edit_args["message_id"] == 888
        disabled_btn = edit_args["reply_markup"]["inline_keyboard"][0][0]
        assert "Pricing Plans" in disabled_btn["text"]
        assert "(Disabled)" not in disabled_btn["text"]
        assert "(disabled)" not in disabled_btn["text"].lower()
        assert disabled_btn["callback_data"] == "noop"


def test_support_redirect_with_predefined_message(app_instance):
    """Test contact and pricing redirects use Support (instead of Sales) and include pre-filled messages."""
    from unittest.mock import MagicMock
    from app.models import MenuButton

    app_instance.telegram_service.send_message = MagicMock(return_value=True)

    with app_instance.app_context():
        # 1. Check btn_contact in MenuButton
        contact_btn = db.session.get(MenuButton, "btn_contact")
        assert contact_btn is not None
        assert "Connect With Team" in contact_btn.text
        assert "Sales" not in contact_btn.text
        assert "?text=" in contact_btn.url

        # 2. Check /contact command output
        update_contact = {
            "update_id": 50001,
            "message": {
                "message_id": 901,
                "from": {"id": 654321, "first_name": "SupportTester"},
                "chat": {"id": 654321, "type": "private"},
                "text": "/contact",
            },
        }
        app_instance.bot_logic.handle_update(update_contact)
        app_instance.telegram_service.send_message.assert_called()
        call_obj = app_instance.telegram_service.send_message.call_args
        sent_text = call_obj.kwargs.get("text") or (call_obj.args[1] if len(call_obj.args) > 1 else "")
        sent_markup = call_obj.kwargs.get("reply_markup") or (call_obj.args[3] if len(call_obj.args) > 3 else {})
        assert "Connect With Team" in sent_text
        assert "Contact Sales" not in sent_text
        inline_btn = sent_markup["inline_keyboard"][0][0]
        assert ("Support" in inline_btn["text"] or "Connect With Team" in inline_btn["text"])
        assert "?text=" in inline_btn["url"]

        # 3. Check pricing plan message inline button
        app_instance.telegram_service.send_message.reset_mock()
        user = db.session.get(BotUser, 654321)
        app_instance.bot_logic._send_pricing_plan(user, chat_id=654321)
        call_obj_price = app_instance.telegram_service.send_message.call_args
        price_markup = call_obj_price.kwargs.get("reply_markup") or (call_obj_price.args[3] if len(call_obj_price.args) > 3 else {})
        price_support_btn = price_markup["inline_keyboard"][0][0]
        assert ("Support" in price_support_btn["text"] or "Connect With Team" in price_support_btn["text"])
        assert "?text=" in price_support_btn["url"]
        assert ("pricing" in price_support_btn["url"].lower() or "demos" in price_support_btn["url"].lower())


def test_user_reply_logged_and_forwarded_to_admin(app_instance):
    """Test incoming user replies are saved in event log and forwarded to admin Telegram."""
    from app.models import BotConfigSetting, UserEventLog

    app_instance.telegram_service.send_message = MagicMock(return_value=True)

    with app_instance.app_context():
        # 1. Set admin_telegram_chat_id
        admin_setting = BotConfigSetting.query.filter_by(key="admin_telegram_chat_id").first()
        if not admin_setting:
            admin_setting = BotConfigSetting(key="admin_telegram_chat_id", value="999888777")
            db.session.add(admin_setting)
        else:
            admin_setting.value = "999888777"
        db.session.commit()

        # 2. Simulate user sending a question / reply to the bot
        user_reply_update = {
            "update_id": 60001,
            "message": {
                "message_id": 105,
                "from": {
                    "id": 123456,
                    "first_name": "Karan",
                    "username": "karan_trader",
                },
                "chat": {"id": 123456, "type": "private"},
                "text": "Hi, how long does the white label deployment take?",
            },
        }

        handled = app_instance.bot_logic.handle_update(user_reply_update)
        assert handled is True

        # Check event logged
        chat_log = UserEventLog.query.filter_by(telegram_id=123456, event_type="user_chat").first()
        assert chat_log is not None
        details = json.loads(chat_log.details)
        assert "Hi, how long does the white label deployment take?" in details["text"]

        # Check forwarded to admin
        app_instance.telegram_service.send_message.assert_called()
        calls = app_instance.telegram_service.send_message.call_args_list
        admin_call = [c for c in calls if (c.kwargs.get("chat_id") == 999888777 or (len(c.args) > 0 and c.args[0] == 999888777))]
        assert len(admin_call) > 0
        forwarded_text = admin_call[0].kwargs.get("text") or admin_call[0].args[1]
        assert "New Message from Lead" in forwarded_text
        assert "Karan" in forwarded_text
        assert "123456" in forwarded_text
        assert "deployment take" in forwarded_text


def test_admin_direct_reply_via_telegram(app_instance):
    """Test admin replying to a forwarded lead notification delivers reply to the lead."""
    from app.models import BotConfigSetting, UserEventLog

    app_instance.telegram_service.send_message = MagicMock(return_value=True)

    with app_instance.app_context():
        # Setup admin setting and existing lead
        admin_setting = BotConfigSetting.query.filter_by(key="admin_telegram_chat_id").first()
        if not admin_setting:
            admin_setting = BotConfigSetting(key="admin_telegram_chat_id", value="999888777")
            db.session.add(admin_setting)
        else:
            admin_setting.value = "999888777"

        lead = BotUser(telegram_id=123456, chat_id=123456, first_name="Karan", username="karan_trader")
        db.session.add(lead)
        db.session.commit()

        # Admin replies to forwarded notification on Telegram
        admin_reply_update = {
            "update_id": 60002,
            "message": {
                "message_id": 201,
                "from": {"id": 999888777, "first_name": "Admin"},
                "chat": {"id": 999888777, "type": "private"},
                "reply_to_message": {
                    "message_id": 199,
                    "text": "📩 New Message from Lead!\n👤 Lead: Karan\n🆔 Telegram ID: <code>123456</code>\n\n💬 Message:\n\"Hi, how long?\"",
                },
                "text": "Setup takes only 24 hours with complete source code.",
            },
        }

        handled = app_instance.bot_logic.handle_update(admin_reply_update)
        assert handled is True

        # Check reply sent to lead
        lead_calls = [
            c for c in app_instance.telegram_service.send_message.call_args_list
            if (c.kwargs.get("chat_id") == 123456 or (len(c.args) > 0 and c.args[0] == 123456))
        ]
        assert len(lead_calls) > 0
        lead_msg_text = lead_calls[0].kwargs.get("text") or lead_calls[0].args[1]
        assert "Setup takes only 24 hours" in lead_msg_text

        # Check admin_dm event logged
        admin_dm_log = UserEventLog.query.filter_by(telegram_id=123456, event_type="admin_dm").first()
        assert admin_dm_log is not None
        dm_details = json.loads(admin_dm_log.details)
        assert "Setup takes only 24 hours" in dm_details["text"]


def test_lead_chat_history_and_reply_api(client, app_instance):
    """Test 2-way chat history GET and POST endpoints in the dashboard."""
    from app.models import AdminUser, UserEventLog

    app_instance.telegram_service.send_message = MagicMock(return_value=True)

    with app_instance.app_context():
        # Create admin and lead
        admin = AdminUser(username="chat_admin", role="admin", is_active=True)
        admin.set_password("AdminPass@123")
        db.session.add(admin)

        lead = BotUser(telegram_id=888999, chat_id=888999, first_name="Vikram", username="vikram_t")
        db.session.add(lead)

        db.session.add(UserEventLog(telegram_id=888999, event_type="start"))
        db.session.add(UserEventLog(telegram_id=888999, event_type="user_chat", details=json.dumps({"text": "Hello, need pricing"})))
        db.session.commit()

    # Login to obtain JWT
    login_res = client.post("/api/auth/login", json={"username": "chat_admin", "password": "AdminPass@123"})
    assert login_res.status_code == 200
    token = login_res.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. GET chat history
    chat_res = client.get("/api/leads/888999/chat", headers=headers)
    assert chat_res.status_code == 200
    chat_data = chat_res.get_json()
    assert chat_data["ok"] is True
    assert len(chat_data["messages"]) == 2
    assert chat_data["messages"][0]["sender"] == "system"
    assert chat_data["messages"][1]["sender"] == "user"
    assert "Hello, need pricing" in chat_data["messages"][1]["text"]

    # 2. POST reply to lead
    reply_res = client.post("/api/leads/888999/chat", json={"text": "Here is our 50% discount plan"}, headers=headers)
    assert reply_res.status_code == 200
    reply_data = reply_res.get_json()
    assert reply_data["ok"] is True

    # Verify telegram send_message was called
    app_instance.telegram_service.send_message.assert_called()
    call_args = app_instance.telegram_service.send_message.call_args
    assert (call_args.kwargs.get("chat_id") == 888999 or call_args.args[0] == 888999)
    sent_text = call_args.kwargs.get("text") or call_args.args[1]
    assert "Here is our 50% discount plan" in sent_text


def test_cmd_id_returns_chat_info(app_instance):
    """Test /id command returns the user's Telegram ID and Chat ID for admin setup."""
    app_instance.telegram_service.send_message = MagicMock(return_value=True)

    with app_instance.app_context():
        update_id = {
            "update_id": 70001,
            "message": {
                "message_id": 305,
                "from": {"id": 1234567, "first_name": "AdminCandidate"},
                "chat": {"id": 1234567, "type": "private"},
                "text": "/id",
            },
        }

        handled = app_instance.bot_logic.handle_update(update_id)
        assert handled is True
        app_instance.telegram_service.send_message.assert_called()
        call_args = app_instance.telegram_service.send_message.call_args
        msg_text = call_args.kwargs.get("text") or call_args.args[1]
        assert "1234567" in msg_text
        assert "Admin Telegram Chat ID" in msg_text


def test_my_chat_member_blocked_and_unblocked(app_instance):
    """Test user blocking bot sends my_chat_member update, marking user as opted-out and cancelling pending jobs."""
    with app_instance.app_context():
        # First capture lead
        user = BotUser(
            telegram_id=555666777,
            chat_id=555666777,
            first_name="BlockTester",
            is_opted_out=False,
        )
        db.session.add(user)
        job = FollowupJob(
            telegram_id=555666777,
            step_number=2,
            status="pending",
            scheduled_at=datetime.now(timezone.utc) + timedelta(minutes=5),
        )
        db.session.add(job)
        db.session.commit()

        # User blocks bot (status: kicked)
        block_update = {
            "update_id": 80001,
            "my_chat_member": {
                "chat": {"id": 555666777, "type": "private"},
                "from": {"id": 555666777, "first_name": "BlockTester"},
                "new_chat_member": {"status": "kicked"},
            },
        }
        handled = app_instance.bot_logic.handle_update(block_update)
        assert handled is True

        user = db.session.get(BotUser, 555666777)
        assert user.is_opted_out is True

        job = db.session.get(FollowupJob, job.id)
        assert job.status == "cancelled"

        # User unblocks bot (status: member)
        unblock_update = {
            "update_id": 80002,
            "my_chat_member": {
                "chat": {"id": 555666777, "type": "private"},
                "from": {"id": 555666777, "first_name": "BlockTester"},
                "new_chat_member": {"status": "member"},
            },
        }
        handled = app_instance.bot_logic.handle_update(unblock_update)
        assert handled is True

        user = db.session.get(BotUser, 555666777)
        assert user.is_opted_out is False


def test_followup_job_stops_retrying_on_403_blocked(app_instance):
    """Test followup job encountering 403 Forbidden auto-opts out user and cancels without retrying."""
    app_instance.telegram_service.send_photo = MagicMock(return_value=False)
    app_instance.telegram_service.last_is_blocked = True
    app_instance.telegram_service.last_error = 'Telegram API sendPhoto error 403: {"ok":false,"error_code":403,"description":"Forbidden: bot was blocked by the user"}'

    with app_instance.app_context():
        user = BotUser(
            telegram_id=999111222,
            chat_id=999111222,
            first_name="AutoBlockTester",
            is_opted_out=False,
        )
        db.session.add(user)
        msg = CampaignMessage(
            step_number=2,
            title="Step 2",
            message_text="Step 2 text",
            delay_minutes=2,
            media_type="photo",
            media_urls="data/uploads/test.jpg",
            is_active=True,
        )
        db.session.add(msg)
        db.session.commit()
        job = FollowupJob(
            telegram_id=999111222,
            step_number=2,
            message_id=msg.id,
            status="pending",
            scheduled_at=datetime.now(timezone.utc) - timedelta(minutes=1),
        )
        db.session.add(job)
        db.session.commit()

        result = app_instance.followup_service.execute_single_job(job.id)
        assert result == "cancelled"

        user = db.session.get(BotUser, 999111222)
        assert user.is_opted_out is True

        job = db.session.get(FollowupJob, job.id)
        assert job.status == "cancelled"
        assert job.retry_count == 0  # Zero retries, cancelled immediately!








