"""
Follow-up Scheduler

Manages follow-up task scheduling and execution.
"""

try:
    from backend.db.session import SessionLocal
    from backend.db.models import Tasks, Messages, People
except ImportError:
    from db.session import SessionLocal
    from db.models import Tasks, Messages, People
from datetime import datetime, timedelta
from sqlalchemy import text

class FollowupScheduler:
    def __init__(self):
        self.db = SessionLocal()

    def schedule_followup(self, person_id, delay_days=7):
        """
        Schedule a follow-up task for a person.

        Args:
            person_id (int): ID of the person
            delay_days (int): Days to wait before follow-up
        """
        scheduled_for = datetime.utcnow() + timedelta(days=delay_days)
        
        task = Tasks(
            task_name=f'followup_{person_id}',
            person_id=person_id,
            scheduled_for=scheduled_for,
            completed=False
        )
        self.db.add(task)
        self.db.commit()
        return task

    def get_pending_followups(self):
        """
        Get all pending follow-up tasks that are due.

        Returns:
            list: List of Task objects ready for execution
        """
        now = datetime.utcnow()
        pending = self.db.query(Tasks).filter(
            Tasks.scheduled_for <= now,
            Tasks.completed == False
        ).all()
        return pending

    def mark_followup_done(self, task_id):
        """Mark a follow-up task as completed."""
        task = self.db.query(Tasks).filter(Tasks.id == task_id).first()
        if task:
            task.completed = True
            self.db.commit()

    def get_followup_count(self, person_id):
        """Get number of follow-ups already sent to a person."""
        count = self.db.query(Tasks).filter(
            Tasks.person_id == person_id,
            Tasks.completed == True
        ).count()
        return count

    def classify_reply_sentiment(self, reply_text):
        """
        Classify sentiment of a reply.

        Returns:
            str: 'interested', 'not_interested', 'busy', 'no_reply'
        """
        text = reply_text.lower()
        
        # Check not_interested FIRST before interested (because it contains 'interested')
        not_interested_keywords = ['not interested', 'no thanks', 'pass', 'not for me', 'decline']
        if any(word in text for word in not_interested_keywords):
            return 'not_interested'
        
        interested_keywords = ['interested', 'yes', 'great', 'love', 'perfect', 'excited', 'definitely', 'absolutely']
        if any(word in text for word in interested_keywords):
            return 'interested'
        
        busy_keywords = ['busy', 'later', 'soon', 'time', 'schedule', 'swamped', 'overwhelmed']
        if any(word in text for word in busy_keywords):
            return 'busy'
        
        return 'no_reply'

    def close(self):
        """Close database session."""
        self.db.close()
