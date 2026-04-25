from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import os
import asyncio

scheduler = AsyncIOScheduler()

async def daily_job():
    # Import here to avoid circular imports
    try:
        from backend.daily_outreach import daily_outreach
    except ImportError:
        from daily_outreach import daily_outreach
    await daily_outreach()

DAILY_RUN_TIME = os.getenv('DAILY_RUN_TIME', '09:00')
hour, minute = DAILY_RUN_TIME.split(':')

scheduler.add_job(daily_job, CronTrigger(hour=int(hour), minute=int(minute)))

def start_scheduler():
    scheduler.start()

def stop_scheduler():
    scheduler.shutdown()