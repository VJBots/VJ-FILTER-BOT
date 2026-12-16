# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

"""Join requests: auto approve, and deliver the pending file after a force-subscribe request.

File delivery reuses the /start handler in plugins/commands.py, so there is one copy of that logic.
"""

import asyncio
import logging

from pyrogram import Client, filters
from pyrogram.errors import FloodWait
from pyrogram.types import ChatJoinRequest

import fsub
from bg import spawn
from database.users_chats_db import db
from info import AUTO_APPROVE_MODE, UPDATES_CHANNEL_LINK
from plugins.Extra.utils import ensure_user

logger = logging.getLogger(__name__)


async def approve(client, request):
    user, chat = request.from_user, request.chat
    try:
        try:
            await client.approve_chat_join_request(chat.id, user.id)
        except FloodWait as e:
            await asyncio.sleep(e.value)
            await client.approve_chat_join_request(chat.id, user.id)
    except Exception as e:
        return logger.warning("Could not approve %s in %s: %s", user.id, chat.id, e)
    await ensure_user(user)
    try:
        await client.send_message(user.id, f"<b>ʜᴇʟʟᴏ {user.mention} 👋,\n\nʏᴏᴜʀ ʀᴇǫᴜᴇsᴛ ᴛᴏ ᴊᴏɪɴ {chat.title} ɪs ᴀᴘᴘʀᴏᴠᴇᴅ.\n\nᴘᴏᴡᴇʀᴇᴅ ʙʏ - {UPDATES_CHANNEL_LINK}</b>")
    except Exception:
        pass  # user never started the bot, or blocked it


async def deliver_pending(client, request):
    user = request.from_user
    await fsub.add_request(request.chat.id, user.id)
    if await fsub.missing(client, user.id):
        return   # other chats are still left
    await ensure_user(user)
    data = await db.get_msg_command(user.id)
    if not data:
        return
    await db.set_msg_command(user.id, com=None)  # never deliver the same request twice
    from plugins.commands import start  # imported here to avoid a load-order cycle
    message = await client.send_message(user.id, "<b>✅ Request received.</b>")
    message.from_user = user
    message.command = ["start", data]
    await start(client, message)


@Client.on_chat_join_request(filters.group | filters.channel)
async def auto_approve(client, request: ChatJoinRequest):
    # background tasks: a burst of join requests never blocks other commands
    mode = (await fsub.chats()).get(request.chat.id)
    if mode is None:
        if AUTO_APPROVE_MODE:
            spawn(approve(client, request))
    elif mode == "request":
        spawn(deliver_pending(client, request))
