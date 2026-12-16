# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01


# Clone Code Credit : YT - @Tech_VJ / TG - @VJ_Bots / GitHub - @VJBots

"""Shared in-memory state of the clone bots. Every key starts with the bot id, so clones never mix."""

import asyncio
import contextlib
import time

from bg import Capped
from info import PUBLIC_FILE_CHANNEL

from kurigram_compat import ListenerTimeout

TIMEOUTS = (asyncio.TimeoutError, ListenerTimeout)

RESULTS = Capped(3000)    # (bot_id, key) -> search shown in one result message
SPELLING = Capped(1000)   # (bot_id, key) -> (owner_id, suggested titles)
FILE_IDS = Capped(20000)  # (bot_id, main bot file_id) -> this clone's file_id
CLONES = {}               # bot_id -> running clone client (so /deleteclone can stop it)

_asking = {}              # chat id -> time until which the chat is answering a question of the bot


@contextlib.asynccontextmanager
async def asking(chat_id):
    """While a chat answers a question (/settings, /broadcast), its messages are not treated as searches."""
    _asking[chat_id] = float('inf')
    try:
        yield
    finally:
        _asking[chat_id] = time.monotonic() + 3  # the last answer may still be on its way through the handlers


def is_asking(chat_id):
    until = _asking.get(chat_id)
    if until is None:
        return False
    if until > time.monotonic():
        return True
    del _asking[chat_id]
    return False


def _channel():
    """The PUBLIC channel (username) the main bot hands files to. It must be public so that every clone bot
    can read it without joining, and the main bot must be admin there. Empty = not set up."""
    value = str(PUBLIC_FILE_CHANNEL or '').strip()
    for prefix in ('https://t.me/', 'http://t.me/', 't.me/', '@'):
        if value.lower().startswith(prefix):
            value = value[len(prefix):]
    return value.strip('/')


FILE_CHANNEL = _channel()
