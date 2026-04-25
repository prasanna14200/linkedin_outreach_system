import asyncio
from backend.agents.lead_agent import LeadAgent
from backend.db.session import SessionLocal
from backend.db.models import People

async def main():
    agent = LeadAgent()
    profiles = await agent.discover_leads()
    
    with SessionLocal() as db:
        for profile in profiles:
            # Check if exists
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
    print(f"Saved {len(profiles)} profiles")

if __name__ == "__main__":
    asyncio.run(main())