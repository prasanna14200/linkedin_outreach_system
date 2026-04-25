import pytest
from backend.agents.message_agent import MessageAgent

def test_message_generation():
    agent = MessageAgent()
    profile = {'name': 'John Doe', 'title': 'AI Engineer', 'company': 'Tech Corp', 'about': 'Works on ML'}
    sender = {'name': 'You', 'domain': 'AI', 'value_offer': 'Build AI systems'}
    message = agent.generate_message(profile, sender)
    assert len(message) <= 300
    assert 'John' in message