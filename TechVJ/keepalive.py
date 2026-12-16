# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import asyncio
import logging
import aiohttp
import traceback
from info import *

async def ping_server():
    if not STREAM_URL:
        return
    sleep_time = PING_INTERVAL
    while True:
        await asyncio.sleep(sleep_time)
        try:
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=10)
            ) as session:
                async with session.get(STREAM_URL) as resp:
                    logging.info("Pinged server with response: {}".format(resp.status))
        except (asyncio.TimeoutError, TimeoutError):
            logging.warning("Couldn't connect to the site URL..!")
        except Exception:
            traceback.print_exc()

