"""
Message Generation Agent

Generates personalized connection messages using Phi-3 Mini.
"""

try:
    from backend.llm.ollama_client import OllamaClient
    from backend.llm.prompts import MESSAGE_PROMPT
except ImportError:
    from llm.ollama_client import OllamaClient
    from llm.prompts import MESSAGE_PROMPT
import os

class MessageAgent:
    def __init__(self):
        self.client = OllamaClient(os.getenv('MESSAGE_MODEL', 'phi3'))

    def generate_message(self, profile_data, sender_persona):
        """
        Generate a personalized message.

        Args:
            profile_data (dict): Profile info
            sender_persona (dict): Sender details

        Returns:
            str: Generated message
        """
        prompt = MESSAGE_PROMPT.format(
            name=profile_data.get('name', ''),
            title=profile_data.get('title', ''),
            company=profile_data.get('company', ''),
            about=profile_data.get('about', ''),
            my_name=sender_persona.get('name', ''),
            my_domain=sender_persona.get('domain', ''),
            my_value_offer=sender_persona.get('value_offer', '')
        )
        return self.client.generate(prompt)