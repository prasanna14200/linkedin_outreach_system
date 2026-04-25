import asyncio
from playwright.async_api import async_playwright
import os
from .stealth_config import random_delay

class LinkedInBot:
    def __init__(self):
        self.email = os.getenv('LINKEDIN_EMAIL')
        self.password = os.getenv('LINKEDIN_PASSWORD')
        self.browser = None
        self.page = None

    async def login(self):
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(headless=False)  # For testing, not headless
        self.page = await self.browser.new_page()
        await self.page.goto("https://www.linkedin.com/login")
        await self.page.fill("#username", self.email)
        await self.page.fill("#password", self.password)
        await self.page.click("button[type='submit']")
        await self.page.wait_for_load_state('networkidle')
        # Check for CAPTCHA
        if await self.page.locator("text=CAPTCHA").count() > 0:
            print("CAPTCHA detected! Stopping.")
            await self.close()
            raise Exception("CAPTCHA detected")

    async def search_people(self, keyword, max_results=50):
        """
        Search for people on LinkedIn and return profile URLs.
        """
        search_url = f"https://www.linkedin.com/search/results/people/?keywords={keyword}&origin=GLOBAL_SEARCH_HEADER"
        await self.page.goto(search_url)
        await self.page.wait_for_load_state('networkidle')
        await asyncio.sleep(random_delay(5, 10))  # Wait for results

        urls = []
        # Scroll to load more results
        for _ in range(5):  # Scroll a few times
            await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(2)

        # Extract profile URLs
        links = await self.page.query_selector_all("a[href*='/in/']")
        for link in links:
            href = await link.get_attribute('href')
            if href and '/in/' in href and 'linkedin.com/in/' in href:
                full_url = href if href.startswith('http') else f"https://www.linkedin.com{href}"
                urls.append(full_url)
                if len(urls) >= max_results:
                    break

        return list(set(urls))  # Unique URLs

    async def scrape_profile(self, url):
        await self.page.goto(url)
        await self.page.wait_for_load_state('networkidle')
        await asyncio.sleep(random_delay(2, 5))
        name = await self.page.text_content("h1.text-heading-xlarge")
        title = await self.page.text_content("div.text-body-medium")
        company = await self.page.text_content("span[aria-hidden='true']")  # Approximate
        about = await self.page.text_content("div.pv-about__summary-text")
        return {
            'name': name.strip() if name else '',
            'title': title.strip() if title else '',
            'company': company.strip() if company else '',
            'about': about.strip() if about else ''
        }

    async def scrape_profiles(self, urls):
        """
        Scrape multiple profiles.

        Args:
            urls (list): List of profile URLs

        Returns:
            list: List of profile data dicts
        """
        profiles = []
        for url in urls:
            try:
                data = await self.scrape_profile(url)
                data['linkedin_url'] = url
                profiles.append(data)
                await asyncio.sleep(random_delay(5, 15))
            except Exception as e:
                print(f"Error scraping {url}: {e}")
        return profiles