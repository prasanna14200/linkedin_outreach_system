# Prompts for LLM calls

SCORING_PROMPT = """
You are an expert in AI/ML and freelancing domains. Score this LinkedIn profile from 0-100 based on relevance to connecting with AI/ML engineers, freelancers, and startup founders.

Profile data:
Name: {name}
Title: {title}
Company: {company}
About: {about}
Domain tags: {tags}

Scoring rubric:
- Works in AI/ML domain: +30
- Active poster (last 30 days): +20
- Founder or hiring: +20
- Target geography or company type: +15
- Mutual interests or shared tools: +10
- Recently changed role (opportunity): +5

RESPOND WITH ONLY A SINGLE NUMBER FROM 0 TO 100. NO TEXT BEFORE OR AFTER.
Example: 75
"""

MESSAGE_PROMPT = """
Generate a personalized LinkedIn connection message (max 300 characters) based on this profile.

Profile:
Name: {name}
Title: {title}
Company: {company}
About: {about}

Sender persona:
Name: {my_name}
Domain: {my_domain}
Value offer: {my_value_offer}

Rules:
- No selling in first message
- Reference something specific from profile
- Unique per person
- Max 300 characters

Structure:
1. Personalized opening
2. Shared interest
3. Soft connection ask
"""