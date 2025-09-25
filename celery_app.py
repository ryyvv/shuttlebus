import os
from celery import Celery
from django.conf import settings

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'shuttle_system.settings')

app = Celery('shuttle_system')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

# Periodic tasks
from celery.schedules import crontab

app.conf.beat_schedule = {
    'generate-daily-forecasts': {
        'task': 'shuttle_allocation.tasks.generate_daily_forecasts',
        'schedule': crontab(hour=6, minute=0),  # Run daily at 6 AM
    },
    'sync-google-sheets-config': {
        'task': 'shuttle_allocation.tasks.sync_google_sheets_config',
        'schedule': crontab(minute='*/30'),  # Run every 30 minutes
    },
    'send-daily-report': {
        'task': 'shuttle_allocation.tasks.send_daily_report',
        'schedule': crontab(hour=18, minute=0),  # Run daily at 6 PM
    },
    'cleanup-old-forecasts': {
        'task': 'shuttle_allocation.tasks.cleanup_old_forecasts',
        'schedule': crontab(hour=2, minute=0, day_of_week=1),  # Run weekly on Monday at 2 AM
    },
}

app.conf.timezone = 'UTC'