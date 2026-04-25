"""Phase 4 Workflow Orchestration

Orchestrates lead discovery, scoring, messaging, reply detection, and follow-up execution.
"""

import asyncio
import os
from datetime import datetime
from backend.agents.lead_agent import LeadAgent
from backend.agents.scoring_agent import ScoringAgent
from backend.agents.message_agent import MessageAgent
from backend.agents.followup_agent import FollowupAgent
from backend.agents.followup_scheduler import FollowupScheduler
from backend.db.session import SessionLocal
from backend.db.models import People, Messages
from playwright_layer.linkedin_bot import LinkedInBot
from playwright_layer.stealth_config import random_delay

async def phase4_orchestration():
    """Run the Phase 4 outreach workflow."""
    print("\n" + "=" * 60)
    print("PHASE 4: MEMORY + FOLLOW-UP ORCHESTRATION")
    print("=" * 60 + "\n")

    lead_agent = LeadAgent()
    scoring_agent = ScoringAgent()
    message_agent = MessageAgent()
    followup_agent = FollowupAgent()
    scheduler = FollowupScheduler()

    sender_persona = {
        'name': os.getenv('MY_NAME'),
        'domain': os.getenv('MY_DOMAIN'),
        'value_offer': os.getenv('MY_VALUE_OFFER')
    }

    print("[1/5] Discovering new leads from LinkedIn...")
    try:
        profiles = await lead_agent.discover_leads()
        print(f"✓ Found {len(profiles)} potential leads")
    except Exception as e:
        print(f"✗ Lead discovery failed: {e}")
        profiles = []

    print("\n[2/5] Scoring and qualifying leads...")
    with SessionLocal() as db:
        for profile in profiles:
            existing = db.query(People).filter_by(linkedin_url=profile['linkedin_url']).first()
            if not existing:
                person = People(
                    linkedin_url=profile['linkedin_url'],
                    name=profile['name'],
                    title=profile['title'],
                    company=profile['company'],
                    about=profile['about']
                )
                db.add(person)
        db.commit()

        new_people = db.query(People).filter_by(status='new').all()
        for person in new_people:
            profile_data = {
                'name': person.name,
                'title': person.title,
                'company': person.company,
                'about': person.about,
                'domain_tags': person.domain_tags or []
            }
            score = scoring_agent.score_profile(profile_data)
            person.relevance_score = score
            if score >= 70:
                person.status = 'qualified'
        db.commit()
        qualified_count = db.query(People).filter_by(status='qualified').count()

    print(f"✓ Scored {len(new_people)} profiles, {qualified_count} qualified")

    print("\n[3/5] Sending personalized messages...")
    with SessionLocal() as db:
        qualified = db.query(People).filter_by(status='qualified')\
            .order_by(People.relevance_score.desc()).limit(25).all()

        message_count = 0
        for person in qualified:
            profile_data = {
                'name': person.name,
                'title': person.title,
                'company': person.company,
                'about': person.about
            }
            message = message_agent.generate_message(profile_data, sender_persona)

            msg = Messages(person_id=person.id, sent_message=message)
            db.add(msg)
            person.status = 'contacted'
            person.last_contacted = datetime.utcnow()

            message_count += 1
            print(f"  → {person.name} ({person.title})")
            await asyncio.sleep(random_delay(2, 5))

        db.commit()

    print(f"✓ Sent {message_count} messages")

    print("\n[4/5] Checking for replies...")
    with SessionLocal() as db:
        contacted_people = db.query(People).filter_by(status='contacted').all()
        replied_count = 0

        for person in contacted_people:
            last_msg = db.query(Messages).filter_by(person_id=person.id)\
                .order_by(Messages.sent_at.desc()).first()

            if last_msg and last_msg.reply_received:
                sentiment = scheduler.classify_reply_sentiment(last_msg.reply_received)
                person.status = f'replied_{sentiment}'
                replied_count += 1

                if sentiment == 'interested':
                    person.status = 'ready_for_collab'
                    print(f"  → {person.name}: INTERESTED ✓")
                elif sentiment == 'busy':
                    scheduler.schedule_followup(person.id, delay_days=30)
                    print(f"  → {person.name}: BUSY (scheduled 30-day follow-up)")
                elif sentiment == 'not_interested':
                    person.status = 'not_interested'
                    print(f"  → {person.name}: NOT INTERESTED")

        db.commit()

    print(f"✓ Processed {replied_count} replies")

    print("\n[5/5] Executing follow-up tasks...")
    pending_tasks = scheduler.get_pending_followups()

    if pending_tasks:
        with SessionLocal() as db:
            for task in pending_tasks:
                person = db.query(People).filter_by(id=task.person_id).first()
                if person:
                    prior_msg = db.query(Messages).filter_by(person_id=person.id)\
                        .order_by(Messages.sent_at.desc()).first()

                    profile_data = {
                        'name': person.name,
                        'title': person.title,
                        'company': person.company
                    }

                    followup_text = followup_agent.generate_followup(
                        profile_data,
                        prior_msg.sent_message if prior_msg else "Prior connection",
                        sender_persona
                    )

                    followup_count = scheduler.get_followup_count(person.id)
                    if followup_agent.should_followup(person.status, followup_count):
                        print(f"  → Follow-up #{followup_count + 1} to {person.name}")
                        followup_msg = Messages(
                            person_id=person.id,
                            sent_message=f"[FOLLOW-UP] {followup_text}"
                        )
                        db.add(followup_msg)
                        scheduler.mark_followup_done(task.id)
                    else:
                        print(f"  → Max follow-ups reached for {person.name}")
                        scheduler.mark_followup_done(task.id)

            db.commit()
        print(f"✓ Executed {len(pending_tasks)} follow-up tasks")
    else:
        print("✓ No pending follow-ups at this time")

    scheduler.close()

    print("\n" + "=" * 60)
    print("PHASE 4 ORCHESTRATION COMPLETE")
    print("=" * 60 + "\n")
