"""
Profile Analysis + Scoring Agent

Scores profiles using DeepSeek-R1.
"""

try:
    from backend.llm.ollama_client import OllamaClient
    from backend.llm.prompts import SCORING_PROMPT
except ImportError:
    from llm.ollama_client import OllamaClient
    from llm.prompts import SCORING_PROMPT
import os

class ScoringAgent:
    def __init__(self):
        self.client = OllamaClient(os.getenv('SCORING_MODEL', 'deepseek-r1:1.5b'))

    def score_profile(self, profile_data):
        """
        Score a profile 0-100.

        Args:
            profile_data (dict): Profile info

        Returns:
            int: Score
        """
        prompt = SCORING_PROMPT.format(
            name=profile_data.get('name', ''),
            title=profile_data.get('title', ''),
            company=profile_data.get('company', ''),
            about=profile_data.get('about', ''),
            tags=', '.join(profile_data.get('domain_tags', []))
        )

        try:
            response = self.client.generate(prompt)
            # Extract first number from response
            import re
            numbers = re.findall(r'\d+', response.strip())
            if numbers:
                score = int(numbers[0])
                return max(0, min(100, score))  # Clamp to 0-100
            else:
                return 50  # Default score if no number found
        except Exception as e:
            print(f"Scoring failed: {e}, using default score")
            return 50  # Fallback score