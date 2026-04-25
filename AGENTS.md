# AGENTS.md — LinkedIn AI Outreach Agent System

## Project Summary

A fully automated, local-first LinkedIn outreach system that:
- Finds 25 relevant people daily in AI/ML, freelancing, and startup domains
- Generates personalized, value-driven connection messages
- Tracks replies, schedules follow-ups
- Scans for jobs, internships, AI tools, founder activity, and collaboration opportunities
- Delivers one daily summary report
- Runs at near-zero cost using open source models via Ollama

Target user: AI/ML Engineer building a professional network for freelancing, internships, and collaboration.

---

## Risk Acknowledgment (Read Before Building)

LinkedIn prohibits automated scraping and messaging on personal accounts.
The Playwright automation layer carries a real ban risk.
Mitigation strategies are built in (rate limits, delays, human-like behavior), but they do not eliminate risk.
You must accept this risk before deploying automation against a real account.
For initial testing, use a secondary LinkedIn account.

---

## Framework Decision

- **Phase 1–3**: CrewAI — simpler agent definitions, faster to iterate
- **Phase 4+**: Migrate orchestration to LangGraph for stateful follow-up and memory workflows
- **Reason**: CrewAI reduces boilerplate when skill level is mixed. LangGraph is introduced only when state management complexity demands it.

---

## Tech Stack (Final, Zero-Cost)

| Layer | Tool | Reason |
|---|---|---|
| Agent Framework | CrewAI → LangGraph | Simple start, powerful later |
| Backend API | FastAPI | Lightweight, async |
| Scheduler | APScheduler | In-process, no extra service |
| Browser Automation | Playwright (async) | Faster than Selenium, better stealth |
| Database | PostgreSQL + pgvector | Replaces ChromaDB — one service for relational + vector |
| Local LLM Runtime | Ollama | Free, local, no API cost |
| Message Generation Model | Phi-3 Mini (3.8B) | Runs well on 8GB RAM |
| Reasoning / Scoring Model | DeepSeek-R1 Distill 1.5B | Low footprint, good multi-step reasoning |
| Dashboard | Streamlit | Fastest to build, Python-native |
| Deployment (later) | Oracle Cloud Free VPS | Free tier, enough for this stack |
| Secrets Management | python-dotenv + .env file | Never hardcode credentials |

Do NOT use ChromaDB. pgvector handles all vector similarity search inside PostgreSQL.
Do NOT use Llama 3 8B or Mistral 7B on 8GB RAM — they will cause memory pressure and slow the whole system.

---

## System Architecture

```
User Config (.env)
      |
      v
APScheduler (daily trigger)
      |
      v
CrewAI Orchestrator
      |
   ---+-------------------------------------------
   |         |          |           |             |
Lead      Profile    Message    Opportunity   Follow-up
Discovery  Analysis  Generation   Scanner      Agent
Agent      Agent     Agent        Agent
   |         |          |           |             |
   +----+----+          |           |             |
        |               |           |             |
   PostgreSQL     Ollama LLM   PostgreSQL    APScheduler
   (leads table)  (Phi-3 Mini)  (opps table)  (tasks table)
        |
   pgvector
   (profile embeddings)
        |
        v
   Daily Report Agent
        |
        v
   Streamlit Dashboard
```

---

## Folder Structure

```
linkedin-agent/
|
+-- backend/
|   +-- main.py                  # FastAPI entry point
|   +-- scheduler.py             # APScheduler daily job setup
|   +-- agents/
|   |   +-- lead_agent.py        # Lead discovery via LinkedIn search
|   |   +-- scoring_agent.py     # Lead scoring using DeepSeek-R1
|   |   +-- message_agent.py     # Message generation using Phi-3
|   |   +-- opportunity_agent.py # Job/tool/founder scanner
|   |   +-- followup_agent.py    # Follow-up detection and scheduling
|   |   +-- report_agent.py      # Daily summary generation
|   +-- db/
|   |   +-- models.py            # SQLAlchemy table definitions
|   |   +-- session.py           # DB connection and session
|   |   +-- migrations/          # Alembic migration files
|   +-- memory/
|   |   +-- vector_store.py      # pgvector search and upsert helpers
|   +-- llm/
|       +-- ollama_client.py     # Wrapper for Ollama API calls
|       +-- prompts.py           # All prompt templates in one place
|
+-- playwright_layer/
|   +-- linkedin_bot.py          # Login, search, scrape, send message
|   +-- stealth_config.py        # Anti-detection: delays, randomization
|
+-- dashboard/
|   +-- app.py                   # Streamlit dashboard
|
+-- tests/
|   +-- test_scoring.py
|   +-- test_message_gen.py
|   +-- test_db.py
|
+-- .env                         # Secrets — never commit this file
+-- .env.example                 # Template with empty values — commit this
+-- .gitignore
+-- requirements.txt
+-- docker-compose.yml
+-- AGENTS.md
```

---

## Database Schema

### Table: people

```sql
CREATE TABLE people (
    id              SERIAL PRIMARY KEY,
    linkedin_url    TEXT UNIQUE NOT NULL,
    name            TEXT,
    title           TEXT,
    company         TEXT,
    about           TEXT,
    domain_tags     TEXT[],
    relevance_score INTEGER DEFAULT 0,
    last_contacted  TIMESTAMP,
    status          TEXT DEFAULT 'new',  -- new | contacted | replied | ignored | followup
    embedding       VECTOR(384),         -- pgvector, from sentence-transformers
    created_at      TIMESTAMP DEFAULT NOW()
);
```

### Table: messages

```sql
CREATE TABLE messages (
    id              SERIAL PRIMARY KEY,
    person_id       INTEGER REFERENCES people(id),
    sent_message    TEXT,
    sent_at         TIMESTAMP DEFAULT NOW(),
    reply_received  TEXT,
    reply_at        TIMESTAMP
);
```

### Table: opportunities

```sql
CREATE TABLE opportunities (
    id          SERIAL PRIMARY KEY,
    type        TEXT,   -- job | internship | tool | founder | collaboration
    source_url  TEXT,
    description TEXT,
    priority    INTEGER DEFAULT 0,
    seen        BOOLEAN DEFAULT FALSE,
    found_at    TIMESTAMP DEFAULT NOW()
);
```

### Table: tasks

```sql
CREATE TABLE tasks (
    id              SERIAL PRIMARY KEY,
    task_name       TEXT,
    person_id       INTEGER REFERENCES people(id),
    scheduled_for   TIMESTAMP,
    completed       BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMP DEFAULT NOW()
);
```

---

## The 7 Agents — Roles and Responsibilities

### Agent 1: Lead Discovery Agent
- **Tool**: Playwright (LinkedIn search)
- **Input**: Domain keywords from .env (e.g., "AI engineer", "ML founder", "freelance automation")
- **Action**: Search LinkedIn, collect 80–100 profile URLs per day
- **Output**: Raw profile list saved to `people` table with status = 'new'
- **Constraint**: Max 3 searches per session, randomized keyword order each day

### Agent 2: Profile Analysis + Scoring Agent
- **Model**: DeepSeek-R1 Distill 1.5B via Ollama
- **Input**: Profile data (title, company, about, recent posts)
- **Action**: Score each profile 0–100 using the scoring rubric below
- **Output**: Update `relevance_score` and `domain_tags` in `people` table
- **Constraint**: Only profiles with score >= 70 are queued for outreach today

Scoring Rubric:
- Works in AI/ML domain: +30
- Active poster (last 30 days): +20
- Founder or hiring: +20
- Target geography or company type: +15
- Mutual interests or shared tools: +10
- Recently changed role (opportunity): +5

### Agent 3: Message Generation Agent
- **Model**: Phi-3 Mini via Ollama
- **Input**: Profile data + scoring tags + sender persona from .env
- **Action**: Generate a personalized 3-sentence connection message
- **Output**: Message stored in `messages` table, linked to person
- **Rules**:
  - No selling in the first message
  - Must reference something specific from the profile
  - Must be unique per person (no templates reused verbatim)
  - Max 300 characters (LinkedIn connection note limit)

Message Structure:
1. Personalized opening referencing something real from their profile
2. One sentence on your shared domain or interest
3. Soft connection ask — no ask for anything in return

### Agent 4: Memory + CRM Agent
- **Tool**: PostgreSQL + pgvector
- **Input**: Sent messages, replies, profile embeddings
- **Action**: Store conversation state, compute profile similarity embeddings, detect reply sentiment
- **Output**: Update person status, schedule follow-up tasks if reply received
- **Key logic**: If reply contains "busy" or "later" → create follow-up task 30 days out

### Agent 5: Opportunity Scanner Agent
- **Tool**: Playwright (LinkedIn feed scan)
- **Input**: Keyword list from .env (e.g., "hiring AI engineer", "looking for freelancer", "AI tool launch")
- **Action**: Scan LinkedIn feed and relevant profiles for posts matching opportunity keywords
- **Output**: Insert into `opportunities` table, flag for daily report
- **Runs**: Once daily, separate from outreach session

### Agent 6: Follow-up Agent
- **Tool**: APScheduler + Playwright
- **Input**: `tasks` table entries where `scheduled_for <= now()` and `completed = false`
- **Action**: Generate context-aware follow-up message using prior conversation history, send via Playwright
- **Output**: Update task as completed, insert new message record
- **Constraint**: Max 5 follow-ups per day, never follow up more than 3 times per person

### Agent 7: Daily Report Agent
- **Tool**: Python + Streamlit
- **Input**: All tables from the current day
- **Action**: Aggregate stats, surface top opportunities, list pending follow-ups
- **Output**: Dashboard update + optional terminal print summary

Report format:
```
--- Daily Summary: {date} ---
People contacted today: 25
Replies received: X
Follow-ups sent: X
Pending follow-ups: X

Opportunities found:
  - Jobs/Internships: X
  - Founders to connect: X
  - Useful AI tools: X
  - Collaboration requests: X

Top 3 people to prioritize today:
  1. [Name] — [Reason]
  2. [Name] — [Reason]
  3. [Name] — [Reason]
```

---

## .env File Structure

```env
# LinkedIn credentials
LINKEDIN_EMAIL=your_email@example.com
LINKEDIN_PASSWORD=your_password

# Search configuration
SEARCH_KEYWORDS=AI engineer,ML founder,freelance automation,AI workflow,LLM developer
OPPORTUNITY_KEYWORDS=hiring AI,looking for freelancer,AI tools launch,workflow automation
TARGET_DAILY_OUTREACH=25

# Sender persona (used in message generation)
MY_NAME=Your Name
MY_DOMAIN=AI/ML systems and automation
MY_VALUE_OFFER=I build practical AI workflow systems and want to connect with people solving similar problems

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/linkedin_agent

# Ollama
OLLAMA_BASE_URL=http://localhost:11434
MESSAGE_MODEL=phi3
SCORING_MODEL=deepseek-r1:1.5b

# Scheduler
DAILY_RUN_TIME=09:00  # 24hr format, local time
```

---

## LinkedIn Automation Safety Rules

The Playwright layer must follow all of these rules or the account risks being banned:

1. Max 25 connection requests per day — hard limit, enforced in code
2. Random delay between each action: 30–90 seconds (use `random.uniform(30, 90)`)
3. Random delay between each message: 45–120 seconds
4. Do not run outreach and feed scanning in the same session
5. Rotate the order of search keywords daily
6. Never send the same message text twice (hash check before send)
7. Run at randomized times within a 2-hour window of `DAILY_RUN_TIME`
8. If LinkedIn shows a CAPTCHA or verification prompt, stop immediately and alert via console
9. Use a real browser profile (Playwright persistent context), not headless mode initially
10. Test all automation on a secondary LinkedIn account before using your main account

---

## Build Phases and Success Criteria

Each phase must pass all criteria before moving to the next.

### Phase 1 — Foundation (Week 1)
Goal: Data layer and message generation work manually

- [ ] PostgreSQL running with all 4 tables created and seeded with test data
- [ ] pgvector extension installed and `embedding` column functional
- [ ] Ollama installed with `phi3` and `deepseek-r1:1.5b` models pulled
- [ ] `ollama_client.py` can call both models and return text
- [ ] Given a manually pasted profile URL + text, `message_agent.py` returns a personalized message
- [ ] All secrets loaded from `.env`, nothing hardcoded
- [ ] `.gitignore` excludes `.env`, `__pycache__`, `.playwright`

### Phase 2 — LinkedIn Scraping (Week 2)
Goal: Bot can log in and extract profile data

- [ ] Playwright logs into LinkedIn using `.env` credentials
- [ ] Bot searches a keyword and extracts 10 profile URLs
- [ ] Bot opens a profile and extracts: name, title, company, about text
- [ ] Extracted data is saved to `people` table
- [ ] All delays and safety rules from the safety section are implemented
- [ ] Bot stops and prints warning if CAPTCHA is detected

### Phase 3 — Scoring + Automated Send (Week 3)
Goal: Full daily outreach loop runs end to end

- [ ] Scoring agent scores all 'new' profiles and updates `relevance_score`
- [ ] Only profiles with score >= 70 are selected for outreach
- [ ] Message agent generates unique messages for each selected profile
- [ ] Bot sends messages via Playwright with safety delays applied
- [ ] Hash check prevents duplicate messages
- [ ] APScheduler triggers the full pipeline daily at configured time
- [ ] After each run, terminal prints a brief summary

### Phase 4 — Memory + Follow-up (Week 4)
Goal: System tracks replies and schedules intelligent follow-ups

- [ ] Bot scans LinkedIn inbox and extracts new replies
- [ ] Replies are saved to `messages` table and `people.status` is updated
- [ ] Reply sentiment is classified (interested / not interested / busy / no reply)
- [ ] Follow-up tasks are created automatically based on reply sentiment
- [ ] Follow-up agent sends context-aware follow-up messages on schedule
- [ ] Max 3 follow-ups per person enforced in code
- [ ] Migrate orchestration to LangGraph for stateful workflow management

### Phase 5 — Opportunity Scanner + Dashboard (Week 5)
Goal: System surfaces jobs, tools, and collaboration leads daily

- [ ] Opportunity scanner searches LinkedIn feed for keyword-matching posts
- [ ] Opportunities are classified by type and saved to `opportunities` table
- [ ] Streamlit dashboard shows all daily stats, opportunities, and pending follow-ups
- [ ] Dashboard is accessible at `localhost:8501`
- [ ] Daily report agent generates the summary format defined above

### Phase 6 — Deployment (Week 6)
Goal: System runs 24/7 on Oracle Cloud free VPS

- [ ] Docker Compose file runs PostgreSQL + backend + dashboard as services
- [ ] Playwright runs in headless mode on VPS
- [ ] `.env` is not in the repository, set as environment variables on VPS
- [ ] System survives a reboot and resumes scheduled jobs
- [ ] Dashboard accessible via VPS public IP

---

## Coding Standards

1. Use Python 3.11+
2. All database access through SQLAlchemy ORM — no raw SQL strings except in migrations
3. All LLM calls through `ollama_client.py` — agents never call Ollama directly
4. All prompts defined in `prompts.py` — never inline prompt strings in agent files
5. Every agent function has a docstring explaining input, action, and output
6. No hardcoded values — use `.env` for all config
7. If an agent fails, log the error and continue — never crash the daily pipeline
8. Keep each agent file under 150 lines — split into helpers if it grows larger
9. Write one unit test per agent before marking a phase complete
10. No over-engineering: if a simple function works, do not wrap it in a class

---

## What This System Will NOT Do (Scope Boundaries)

- It will not auto-accept inbound connection requests
- It will not post content to your LinkedIn feed
- It will not manage multiple LinkedIn accounts
- It will not train or fine-tune any model (that is a future phase, not part of this build)
- It will not send messages to people who have not yet accepted the connection request

---

## Future Phase (Month 2+): Custom Scoring Model

After collecting 500+ data points (sent messages + reply outcomes), you can train a lightweight classifier:
- Input: profile embedding + message text
- Output: probability of positive reply
- Stack: sentence-transformers for embeddings + XGBoost for classification
- This replaces the LLM scorer for routine decisions, reducing latency significantly
- Only train this after you have real reply data — do not build it speculatively

---

## Quick Start Commands

```bash
# 1. Install Ollama and pull models
curl -fsSL https://ollama.com/install.sh | sh
ollama pull phi3
ollama pull deepseek-r1:1.5b

# 2. Start PostgreSQL and enable pgvector
psql -U postgres -c "CREATE DATABASE linkedin_agent;"
psql -U postgres -d linkedin_agent -c "CREATE EXTENSION vector;"

# 3. Install Python dependencies
pip install fastapi uvicorn sqlalchemy asyncpg alembic crewai playwright \
            streamlit python-dotenv pgvector sentence-transformers apscheduler

# 4. Install Playwright browsers
playwright install chromium

# 5. Copy and fill in your .env
cp .env.example .env

# 6. Run the backend
uvicorn backend.main:app --reload

# 7. Run the dashboard
streamlit run dashboard/app.py
```
