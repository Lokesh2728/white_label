import os
from celery import Celery

REDIS_URL = os.getenv("REDIS_URL", os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"))

celery_app = Celery(
    "followup_bot",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["app.tasks.followup_tasks", "app.tasks.scheduler_tasks"],
)

celery_app.conf.update(
    timezone=os.getenv("BOT_TIMEZONE", "UTC"),
    enable_utc=True,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        "check-due-followup-jobs-every-30s": {
            "task": "app.tasks.scheduler_tasks.check_due_followup_jobs",
            "schedule": 30.0,
        },
    },
)
