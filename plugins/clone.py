# Don't Remove Credit Tg - @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot https://youtube.com/@Tech_VJ
# Ask Doubt on telegram @KingVJ01

# Clone Code Credit : YT - @Tech_VJ / TG - @VJ_Bots / GitHub - @VJBots

import asyncio
import html
import logging
import re

from pyrogram import Client, filters

from bot_commands import set_clone_commands
from kurigram_compat import BotClient
from CloneTechVJ.cache import CLONES, TIMEOUTS, asking
from database.users_chats_db import db
from info import API_ID, API_HASH, CLONE_MODE
from utils import temp

logger = logging.getLogger(__name__)

BOTFATHER_ID = 93372553
TOKEN = re.compile(r"\b(\d{5,}:[A-Za-z0-9_-]{30,})\b")
START_TIMEOUT = 60  # seconds a clone bot may take to log in


def from_botfather(message):
    """True when the message was forwarded from @BotFather (uses forward_origin)."""
    sender = getattr(message.forward_origin, 'sender_user', None)
    return bool(sender and sender.id == BOTFATHER_ID)


async def start_clone(token):
    """Log a clone bot in and keep it running. Returns the running client."""
    bot_id = int(token.split(':')[0])
    running = CLONES.get(bot_id)
    if running:
        return running
    client = BotClient(
        f"clone_{bot_id}", API_ID, API_HASH,
        bot_token=token,
        plugins={"root": "CloneTechVJ"},
        in_memory=True,  # no session file on disk: faster start, and nothing left behind
        sleep_threshold=10,
    )
    await client.start()
    CLONES[client.me.id] = client
    try:
        await set_clone_commands(client)
    except Exception as e:
        logger.info("Commands of clone %s not set: %s", client.me.id, e)  # the bot works without the menu
    return client


async def stop_clone(bot_id):
    client = CLONES.pop(bot_id, None)
    if client:
        try:
            await client.stop()
        except Exception as e:
            logger.info("Clone %s did not stop cleanly: %s", bot_id, e)


@Client.on_message(filters.command('clone') & filters.private)  # never ask for a bot token in a group
async def clone_menu(client, message):
    if not CLONE_MODE or not message.from_user:
        return
    user_id = message.from_user.id
    if await db.is_clone_exist(user_id):
        return await message.reply("**ʏᴏᴜ ʜᴀᴠᴇ ᴀʟʀᴇᴀᴅʏ ᴄʟᴏɴᴇᴅ ᴀ ʙᴏᴛ ᴅᴇʟᴇᴛᴇ ғɪʀsᴛ ɪᴛ ʙʏ /deleteclone**")
    try:
        async with asking(message.chat.id):
            techvj = await client.ask(message.chat.id, "<b>1) sᴇɴᴅ <code>/newbot</code> ᴛᴏ @BotFather\n2) ɢɪᴠᴇ ᴀ ɴᴀᴍᴇ ꜰᴏʀ ʏᴏᴜʀ ʙᴏᴛ.\n3) ɢɪᴠᴇ ᴀ ᴜɴɪǫᴜᴇ ᴜsᴇʀɴᴀᴍᴇ.\n4) ᴛʜᴇɴ ʏᴏᴜ ᴡɪʟʟ ɢᴇᴛ ᴀ ᴍᴇssᴀɢᴇ ᴡɪᴛʜ ʏᴏᴜʀ ʙᴏᴛ ᴛᴏᴋᴇɴ.\n5) ꜰᴏʀᴡᴀʀᴅ ᴛʜᴀᴛ ᴍᴇssᴀɢᴇ ᴛᴏ ᴍᴇ.\n\n/cancel - ᴄᴀɴᴄᴇʟ ᴛʜɪs ᴘʀᴏᴄᴇss.</b>", timeout=300)
    except TIMEOUTS:
        return await message.reply('<b>ᴛɪᴍᴇᴅ ᴏᴜᴛ ⏳ sᴇɴᴅ /clone ᴛᴏ sᴛᴀʀᴛ ᴀɢᴀɪɴ</b>')
    if not techvj.text:
        return await message.reply('<b>sᴏᴍᴇᴛʜɪɴɢ ᴡᴇɴᴛ ᴡʀᴏɴɢ 😕</b>')
    if techvj.text.strip() == '/cancel':
        return await message.reply('<b>ᴄᴀɴᴄᴇʟᴇᴅ ᴛʜɪs ᴘʀᴏᴄᴇss 🚫</b>')
    if not from_botfather(techvj):
        return await message.reply('<b>ɴᴏᴛ ꜰᴏʀᴡᴀʀᴅᴇᴅ ꜰʀᴏᴍ @BotFather 😑</b>')
    found = TOKEN.search(techvj.text)
    if not found:
        return await message.reply('<b>sᴏᴍᴇᴛʜɪɴɢ ᴡᴇɴᴛ ᴡʀᴏɴɢ 😕</b>')
    bot_token = found.group(1)
    bot_id = int(bot_token.split(':')[0])
    if bot_id == temp.ME or bot_id in CLONES or await db.bot.find_one({'bot_id': bot_id}, {'_id': 1}):
        return await message.reply('<b>ᴛʜɪs ʙᴏᴛ ɪs ᴀʟʀᴇᴀᴅʏ ᴜsᴇᴅ 🚫</b>')

    msg = await message.reply_text("**👨‍💻 ᴡᴀɪᴛ ᴀ ᴍɪɴᴜᴛᴇ ɪ ᴀᴍ ᴄʀᴇᴀᴛɪɴɢ ʏᴏᴜʀ ʙᴏᴛ ❣️**")
    started = None
    try:
        started = await asyncio.wait_for(start_clone(bot_token), START_TIMEOUT)
        await db.add_clone_bot(started.me.id, user_id, bot_token)
        await msg.edit_text(f"<b>sᴜᴄᴄᴇssғᴜʟʟʏ ᴄʟᴏɴᴇᴅ ʏᴏᴜʀ ʙᴏᴛ: @{started.me.username}.\n\nʏᴏᴜ ᴄᴀɴ ᴄᴜsᴛᴏᴍɪsᴇ ʏᴏᴜʀ ᴄʟᴏɴᴇ ʙᴏᴛ ʙʏ /settings ᴄᴏᴍᴍᴀɴᴅ ɪɴ ʏᴏᴜʀ ᴄʟᴏɴᴇ ʙᴏᴛ</b>")
    except Exception as e:
        await stop_clone(bot_id)  # a bot that could not be saved must not keep running
        error = html.escape(str(e) or type(e).__name__)
        await msg.edit_text(f"⚠️ <b>Bot Error:</b>\n\n<code>{error}</code>\n\n**Kindly forward this message to @KingVJ01 to get assistance.**")


@Client.on_message(filters.command('deleteclone') & filters.private)
async def delete_clone_menu(client, message):
    if not CLONE_MODE or not message.from_user:
        return
    user_id = message.from_user.id
    clone = await db.get_clone(user_id)
    if not clone:
        return await message.reply("**ɴᴏ ᴄʟᴏɴᴇ ʙᴏᴛ ғᴏᴜɴᴅ**")
    await db.delete_clone(user_id)
    await message.reply("**sᴜᴄᴄᴇssғᴜʟʟʏ ᴅᴇʟᴇᴛᴇᴅ ʏᴏᴜʀ ᴄʟᴏɴᴇ ʙᴏᴛ, ʏᴏᴜ ᴄᴀɴ ᴄʀᴇᴀᴛᴇ ᴀɢᴀɪɴ ʙʏ /clone**")
    await stop_clone(clone.get('bot_id'))  # the bot really stops answering


async def restart_bots():
    """Start every saved clone bot, ten at a time. One broken bot never stops the others."""
    bots = await (await db.get_all_bots()).to_list(None)
    gate = asyncio.Semaphore(10)
    started = 0

    async def start_one(bot):
        nonlocal started
        async with gate:
            try:
                await asyncio.wait_for(start_clone(bot['bot_token']), START_TIMEOUT)
                started += 1
            except Exception as e:  # the token is never printed
                logger.warning("Clone bot %s did not start: %s", bot.get('bot_id'), e or type(e).__name__)

    await asyncio.gather(*(start_one(bot) for bot in bots if bot.get('bot_token')))
    logger.info("Clone bots started: %d of %d", started, len(bots))
