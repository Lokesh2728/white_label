import logging
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.scheduler_tasks.check_due_followup_jobs")
def check_due_followup_jobs():
    """Celery Beat task: checks database for due follow-up jobs and dispatches execution."""
    from app import create_app
    from app.config import Config

    app = create_app(Config)
    with app.app_context():
        results = app.followup_service.process_due_jobs(limit=100)
        logger.info(f"Celery Beat check completed: {results}")
        return results
