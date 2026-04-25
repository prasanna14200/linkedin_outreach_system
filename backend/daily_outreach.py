"""Daily outreach workflow for backend execution."""

import asyncio
import os
from backend.agents.lead_agent import LeadAgent
from backend.agents.scoring_agent import ScoringAgent
from backend.agents.message_agent import MessageAgent
from backend.db.session import SessionLocal
from backend.db.models import People, Messages
from playwright_layer.linkedin_bot import LinkedInBot
from playwright_layer.stealth_config import random_delay

async def daily_outreach():
    lead_agent = LeadAgent()
    profiles = await lead_agent.discover_leads()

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

    scoring_agent = ScoringAgent()
    with SessionLocal() as db:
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

    with SessionLocal() as db:
        qualified = db.query(People).filter_by(status='qualified').order_by(People.relevance_score.desc()).limit(25).all()

    message_agent = MessageAgent()
    sender_persona = {
        'name': os.getenv('MY_NAME'),
        'domain': os.getenv('MY_DOMAIN'),
        'value_offer': os.getenv('MY_VALUE_OFFER')
    }

    bot = LinkedInBot()
    await bot.login()

    for person in qualified:
        profile_data = {
            'name': person.name,
            'title': person.title,
            'company': person.company,
            'about': person.about
        }
        message = message_agent.generate_message(profile_data, sender_persona)

        await bot.page.goto(f"{person.linkedin_url}/overlay/contact-info/")
        print(f"Would send to {person.name}: {message}")

        with SessionLocal() as db:
            msg = Messages(person_id=person.id, sent_message=message)
            db.add(msg)
            person.status = 'contacted'
            db.commit()

        await asyncio.sleep(random_delay(45, 120))

    await bot.close()
    print("Daily outreach completed")
