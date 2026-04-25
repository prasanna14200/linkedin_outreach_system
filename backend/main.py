import asyncio
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi import FastAPI, HTTPException
from backend.db.session import SessionLocal, database_available
from backend.db.models import People, Messages
from backend.agents.message_agent import MessageAgent
from backend.agents.scoring_agent import ScoringAgent
from backend.agents.followup_scheduler import FollowupScheduler
from backend.orchestration.phase4_workflow import phase4_orchestration

app = FastAPI()

if database_available:
    @app.on_event('startup')
    async def startup_event():
        pass

@app.get('/')
def read_root():
    return {
        'message': 'LinkedIn Agent API',
        'db_status': 'connected' if database_available else 'disconnected',
    }

@app.get('/health')
def health_check():
    return {
        'status': 'ok',
        'database_available': database_available,
    }

@app.post('/run-daily-workflow')
async def run_daily_workflow():
    if not database_available:
        raise HTTPException(status_code=503, detail='Database not available')

    asyncio.create_task(phase4_orchestration())
    return {
        'status': 'started',
        'detail': 'Phase 4 workflow is running in the background.',
    }

@app.get('/pending-followups')
def pending_followups():
    if not database_available:
        raise HTTPException(status_code=503, detail='Database not available')

    scheduler = FollowupScheduler()
    pending = scheduler.get_pending_followups()
    response = []
    for task in pending:
        person = scheduler.db.query(People).filter(People.id == task.person_id).first()
        response.append({
            'task_id': task.id,
            'person_id': task.person_id,
            'person_name': person.name if person else None,
            'scheduled_for': task.scheduled_for.isoformat() if task.scheduled_for else None,
            'completed': task.completed,
        })
    scheduler.close()
    return {'pending_followups': response}

@app.get('/conversation-history/{person_id}')
def conversation_history(person_id: int):
    if not database_available:
        raise HTTPException(status_code=503, detail='Database not available')

    with SessionLocal() as db:
        person = db.query(People).filter(People.id == person_id).first()
        if not person:
            raise HTTPException(status_code=404, detail='Person not found')

        messages = db.query(Messages).filter(Messages.person_id == person_id).order_by(Messages.sent_at.desc()).all()
        return {
            'person': {
                'id': person.id,
                'name': person.name,
                'title': person.title,
                'company': person.company,
                'status': person.status,
                'relevance_score': person.relevance_score,
            },
            'messages': [
                {
                    'id': message.id,
                    'sent_message': message.sent_message,
                    'sent_at': message.sent_at.isoformat() if message.sent_at else None,
                    'reply_received': message.reply_received,
                    'reply_at': message.reply_at.isoformat() if message.reply_at else None,
                }
                for message in messages
            ],
        }

@app.post('/classify-reply')
def classify_reply(payload: dict):
    if not payload or 'reply_text' not in payload:
        raise HTTPException(status_code=400, detail='Missing reply_text in request body')

    scheduler = FollowupScheduler()
    sentiment = scheduler.classify_reply_sentiment(payload['reply_text'])
    scheduler.close()
    return {'sentiment': sentiment}

@app.post('/score-profile')
def score_profile(profile: dict):
    if not database_available:
        raise HTTPException(status_code=503, detail='Database not available')
    agent = ScoringAgent()
    score = agent.score_profile(profile)
    return {'score': score}

@app.post('/generate-message')
def generate_message(profile: dict, sender: dict):
    agent = MessageAgent()
    message = agent.generate_message(profile, sender)
    return {'message': message}
