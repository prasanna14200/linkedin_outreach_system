import asyncio
from backend.agents.lead_agent import LeadAgent

async def main():
    agent = LeadAgent()
    profiles = await agent.discover_leads(max_leads=5)  # Small number for testing
    for profile in profiles:
        print(profile)

if __name__ == "__main__":
    asyncio.run(main())