from celery import Celery
from app.config import settings


celery_app = Celery(
    'dataconduit_worker',
    broker=settings.REDIS_BROKER_URL,
    backend=settings.REDIS_BACKEND_URL,
    include=['app.tasks'],
)
celery_app.conf.update(
    task_serializer='json',
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        'scrape-jobs-every-6-hours': {
            'task': 'app.tasks.scrape_jobs',
            'schedule': 21600.0,
        },
    },
)

