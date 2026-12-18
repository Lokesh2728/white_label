import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.config import Config
from app.models import (
    db,
    BotUser,
    User,
    FollowupJob,
    UserEventLog,
    BotMessageLog,
    CampaignMessage,
    MenuButton,
)
from app.seed_data import reset_campaign_messages_to_whitelabel_flow

app = create_app(Config)

with app.app_context():
    print("Clearing database tables...")
    
    # 1. Clear jobs
    deleted_jobs = FollowupJob.query.delete()
    print(f"  • Deleted {deleted_jobs} followup jobs")
    
    # 2. Clear logs
    deleted_events = UserEventLog.query.delete()
    print(f"  • Deleted {deleted_events} user event logs")
    
    deleted_msg_logs = BotMessageLog.query.delete()
    print(f"  • Deleted {deleted_msg_logs} bot message logs")
    
    # 3. Clear leads / users
    deleted_bot_users = BotUser.query.delete()
    print(f"  • Deleted {deleted_bot_users} bot users")
    
    deleted_users = User.query.delete()
    print(f"  • Deleted {deleted_users} users")
    
    db.session.commit()
    
    # 4. Reset clean campaign messages to the White Label Platform flow
    print("\nRe-seeding clean White Label flow & dynamic menu...")
    reset_campaign_messages_to_whitelabel_flow()
    
    total_msgs = CampaignMessage.query.count()
    total_btns = MenuButton.query.count()
    print(f"  • Campaign messages ready: {total_msgs} messages")
    print(f"  • Dynamic menu buttons ready: {total_btns} buttons")
    
    print("\n✅ Database has been completely cleared and reset fresh!")
