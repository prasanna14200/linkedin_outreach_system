"""
Follow-up Agent

Generates context-aware follow-up messages based on prior conversations.
"""

try:
    from backend.llm.ollama_client import OllamaClient
except ImportError:
    from llm.ollama_client import OllamaClient
import os

FOLLOWUP_PROMPT = """
You are an expert in professional networking follow-ups. Generate a context-aware follow-up message based on the prior interaction.

Prior message sent:
{prior_message}

Context:
Person: {name}
Title: {title}
Company: {company}

Your relationship: {sender_domain}

Generate a brief (max 200 chars) follow-up that:
1. References the prior message subtly
2. Adds new value or insight
3. Keeps the door open for connection
4. Is not too pushy

Follow-up message:
"""

class FollowupAgent:
    def __init__(self):
        self.client = OllamaClient(os.getenv('MESSAGE_MODEL', 'phi3'))

    def generate_followup(self, profile_data, prior_message, sender_persona):
        """
        Generate a context-aware follow-up message.

        Args:
            profile_data (dict): Person's profile
            prior_message (str): The message we sent before
            sender_persona (dict): Sender details

        Returns:
            str: Generated follow-up message
        """
        prompt = FOLLOWUP_PROMPT.format(
            prior_message=prior_message[:100],
            name=profile_data.get('name', 'there'),
            title=profile_data.get('title', ''),
            company=profile_data.get('company', ''),
            sender_domain=sender_persona.get('domain', '')
        )
        return self.client.generate(prompt)

    def should_followup(self, person_status, followup_count):
        """
        Determine if we should send a follow-up.

        Returns:
            bool: True if follow-up should be sent
        """
        # Only follow up if they haven't replied and we haven't hit max
        if person_status == 'contacted' and followup_count < 3:
            return True
        return False
