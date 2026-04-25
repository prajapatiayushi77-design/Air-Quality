from django.apps import AppConfig


class MonitorConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'monitor'
    verbose_name = 'AQI Monitor'
    
    def ready(self):
        """Initialize background tasks when app is ready"""
        from .tasks import start_scheduler
        start_scheduler()
