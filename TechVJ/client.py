# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01
"""Telegram clients used by the web server.

* ``TechVJBot``      - the main bot (loads all plugins, owns the LOG_CHANNEL)
* ``multi_clients``  - {index: Client}; index 0 is the main bot, others come from MULTI_TOKEN* env vars
* ``work_loads``     - {index: number of streams the client is serving right now}
"""

import asyncio
import glob
import hashlib
import logging
import sys
from os import environ
from pathlib import Path
from typing import AsyncGenerator, Dict, Optional, Union

from pyrogram import Client, types

from kurigram_compat import BotClient
from info import SESSION, API_ID, API_HASH, BOT_TOKEN, SLEEP_THRESHOLD
from utils import temp


def _forget_old_login():
    """A saved session keeps the OLD bot logged in. When the token was changed (for example in the owner
    panel) the session file is deleted once, so the bot logs in again with the new token."""
    folder = Path(sys.argv[0]).parent
    marker = folder / f"{SESSION}.token"
    digest = hashlib.sha256(BOT_TOKEN.encode()).hexdigest()
    try:
        old = marker.read_text().strip() if marker.exists() else None
        if old and old != digest:
            for path in glob.glob(str(folder / f"{SESSION}.session*")):
                Path(path).unlink(missing_ok=True)
        if old != digest:
            marker.write_text(digest)
    except OSError as e:
        logging.getLogger(__name__).warning("Could not check the bot token session: %s", e)


_forget_old_login()


class TechVJXBot(BotClient):

    def __init__(self):
        super().__init__(
            name=SESSION,
            api_id=API_ID,
            api_hash=API_HASH,
            bot_token=BOT_TOKEN,
            workers=150,
            plugins={"root": "plugins"},
            sleep_threshold=5,
        )

    async def set_self(self):
        temp.BOT = self

    async def iter_messages(
        self,
        chat_id: Union[int, str],
        limit: int,
        offset: int = 0,
    ) -> Optional[AsyncGenerator["types.Message", None]]:
        """Iterate through a chat sequentially.
        This convenience method does the same as repeatedly calling :meth:`~pyrogram.Client.get_messages` in a loop, thus saving
        you from the hassle of setting up boilerplate code. It is useful for getting the whole chat messages with a
        single call.
        Parameters:
            chat_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the target chat.
                For your personal cloud (Saved Messages) you can simply use "me" or "self".
                For a contact that exists in your Telegram address book you can use his phone number (str).
                
            limit (``int``):
                Identifier of the last message to be returned.
                
            offset (``int``, *optional*):
                Identifier of the first message to be returned.
                Defaults to 0.
        Returns:
            ``Generator``: A generator yielding :obj:`~pyrogram.types.Message` objects.
        Example:
            .. code-block:: python
                for message in app.iter_messages("pyrogram", 1, 15000):
                    print(message.text)
        """
        current = offset
        while True:
            new_diff = min(199, limit - current)  # range below is inclusive: 200 ids at most
            if new_diff < 0:
                return
            messages = await self.get_messages(chat_id, list(range(current, current+new_diff+1)))
            for message in messages:
                yield message
                current += 1


TechVJBot = TechVJXBot()

multi_clients: Dict[int, Client] = {}
work_loads: Dict[int, int] = {}


def parse_tokens() -> Dict[int, str]:
    """MULTI_TOKEN1, MULTI_TOKEN2 ... -> {1: token, 2: token}"""
    names = sorted(n for n in environ if n.startswith("MULTI_TOKEN"))
    return {i + 1: environ[n] for i, n in enumerate(names) if environ[n].strip()}


async def initialize_clients():
    multi_clients[0] = TechVJBot
    work_loads[0] = 0
    all_tokens = parse_tokens()
    if not all_tokens:
        print("No additional clients found, using default client")
        return

    async def start_client(client_id: int, token: str):
        try:
            print(f"Starting - Client {client_id}")
            if client_id == len(all_tokens):
                await asyncio.sleep(2)
                print("This will take some time, please wait...")
            client = await Client(
                name=str(client_id),
                api_id=API_ID,
                api_hash=API_HASH,
                bot_token=token,
                sleep_threshold=SLEEP_THRESHOLD,
                no_updates=True,
                in_memory=True,
            ).start()
            work_loads[client_id] = 0
            return client_id, client
        except Exception:
            logging.error(f"Failed starting Client - {client_id} Error:", exc_info=True)
            return None

    results = await asyncio.gather(*[start_client(i, t) for i, t in all_tokens.items()])
    # a client that failed to start returns None - skip it instead of crashing startup
    multi_clients.update(dict(r for r in results if r))
    if len(multi_clients) > 1:
        print("Multi-Client Mode Enabled")
    else:
        print("No additional clients were initialized, using default client")
