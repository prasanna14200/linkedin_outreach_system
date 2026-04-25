# Anti-detection measures
import random
import asyncio

def random_delay(min_sec=30, max_sec=90):
    return random.uniform(min_sec, max_sec)

async def human_like_delay():
    await asyncio.sleep(random_delay())