"""
AQMPS Background Tasks
APScheduler integration for live data fetching
"""
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from django.core.management import call_command

logger = logging.getLogger(__name__)
scheduler = None


def start_scheduler():
    """Start background scheduler for live data fetching"""
    global scheduler
    
    if scheduler and scheduler.running:
        return  # Already running
    
    try:
        scheduler = BackgroundScheduler(daemon=True)
        
        # Schedule fetch_live_data every hour
        scheduler.add_job(
            lambda: call_command('fetch_live_data'),
            'interval',
            hours=1,
            id='fetch_live_aqi_data',
            name='Fetch Live AQI Data',
            replace_existing=True,
            misfire_grace_time=15
        )
        
        scheduler.start()
        logger.info("APScheduler started - Live data fetching running every hour")
        
    except Exception as e:
        logger.error(f"Error starting APScheduler: {str(e)}")


def stop_scheduler():
    """Stop the background scheduler"""
    global scheduler
    
    if scheduler and scheduler.running:
        try:
            scheduler.shutdown()
            logger.info("APScheduler stopped")
        except Exception as e:
            logger.error(f"Error stopping APScheduler: {str(e)}")
