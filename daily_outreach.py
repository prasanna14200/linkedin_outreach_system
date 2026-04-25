import asyncio
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.daily_outreach import daily_outreach

if __name__ == '__main__':
    asyncio.run(daily_outreach())
