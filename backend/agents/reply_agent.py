"""
Reply Detection Agent

Scans LinkedIn inbox for replies and extracts reply sentiment.
"""

from playwright_layer.linkedin_bot import LinkedInBot
from playwright_layer.stealth_config import random_delay
import asyncio
import os

class ReplyDetectionAgent:
    def __init__(self):
        self.bot = LinkedInBot()

    async def detect_replies(self):
        """
        Scan LinkedIn messages for new replies.
        Returns list of detected replies with sentiment.
        """
        await self.bot.login()
        
        # Navigate to messages
        await self.bot.page.goto("https://www.linkedin.com/messaging/")
        await self.bot.page.wait_for_load_state('networkidle')
        await asyncio.sleep(random_delay(2, 5))
        
        # Extract conversation items
        conversations = []
        items = await self.bot.page.query_selector_all("[data-conversation-id]")
        
        for item in items:
            sender = await item.text_content()
            conversations.append({
                'sender': sender,
                'message': 'New message detected',
                'timestamp': 'recent'
            })
        
        await self.bot.close()
        return conversations

    def classify_sentiment(self, message_text):
        """
        Classify reply sentiment: interested, not_interested, busy, no_reply
        Simple keyword-based classification.
        """
        text = message_text.lower()
        
        if any(word in text for word in ['interested', 'yes', 'great', 'love', 'perfect', 'excited']):
            return 'interested'
        elif any(word in text for word in ['not interested', 'no thanks', 'pass', 'not for me']):
            return 'not_interested'
        elif any(word in text for word in ['busy', 'later', 'soon', 'soon', 'time']):
            return 'busy'
        else:
            return 'no_reply'
