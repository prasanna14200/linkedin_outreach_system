"""
Lead Discovery Agent

Uses Playwright to search LinkedIn and collect profile URLs.
"""

from playwright_layer.linkedin_bot import LinkedInBot
from playwright_layer.stealth_config import random_delay
import asyncio
import os

class LeadAgent:
    def __init__(self):
        self.bot = LinkedInBot()
        self.keywords = os.getenv('SEARCH_KEYWORDS', 'AI engineer').split(',')

    async def discover_leads(self, max_leads=80):
        """
        Search LinkedIn and collect profile data.

        Returns:
            list: List of profile data dicts
        """
        await self.bot.login()
        all_leads = []
        for keyword in self.keywords[:3]:  # Max 3 searches
            urls = await self.bot.search_people(keyword.strip(), max_results=30)
            profiles = await self.bot.scrape_profiles(urls)
            all_leads.extend(profiles)
            await asyncio.sleep(random_delay(30, 90))
        await self.bot.close()
        return all_leads[:max_leads]