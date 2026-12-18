import logging
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.followup_tasks.process_single_followup_job", bind=True, max_retries=3)
def process_single_followup_job(self, job_id: int):
    """Celery worker task: executes a single follow-up job atomically."""
    from app import create_app
    from app.config import Config

    app = create_app(Config)
    with app.app_context():
        status = app.followup_service.execute_single_job(job_id)
        logger.info(f"Celery task for job {job_id} finished with status: {status}")
        return status
