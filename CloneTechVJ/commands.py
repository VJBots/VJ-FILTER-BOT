# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01


# Clone Code Credit : YT - @Tech_VJ / TG - @VJ_Bots / GitHub - @VJBots

import asyncio
import html
import logging

from kurigram_compat import NO_PREVIEW
from pyrogram import Client, filters, enums
from pyrogram.errors import FloodWait
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from shortzy import Shortzy

from bg import delete_later
from CloneTechVJ.cache import RESULTS, FILE_IDS, FILE_CHANNEL as CHANNEL, TIMEOUTS, asking
from CloneTechVJ.database.clone_bot_userdb import clonedb
from database.ia_filterdb import file_db_stats, get_file_details
from database.users_chats_db import db
from info import FILE_PREFIX
from Script import script
from utils import get_size, temp, get_clone_shortlink

logger = logging.getLogger(__name__)

EMPTY_SETTINGS = {'user_id': None, 'url': None, 'api': None, 'tutorial': None, 'update_channel_link': None}
FILE_NOTICE = ("<b>❗️ IMPORTANT</b>\n\nThese files are deleted in <b>10 minutes</b> (copyright). "
               "Forward them to your Saved Messages first.")


async def bot_settings(client):
    return {**EMPTY_SETTINGS, **(await db.get_bot(client.me.id) or {})}


async def is_owner(client, message):
    settings = await bot_settings(client)
    return bool(message.from_user) and settings['user_id'] == message.from_user.id


async def retry_flood(call, *args, **kwargs):
    while True:
        try:
            return await call(*args, **kwargs)
        except FloodWait as e:
            await asyncio.sleep(e.value)


def update_button(settings):
    link = settings['update_channel_link']
    return [[InlineKeyboardButton('🍿 Join update channel', url=link)]] if link else []


def home_keyboard(client, settings, private=True):
    rows = [[InlineKeyboardButton('➕ Add me to your group', url=f'http://t.me/{client.me.username}?startgroup=true')]]
    if private:
        rows.append([InlineKeyboardButton('🕵️ Help', callback_data='help'),
                     InlineKeyboardButton('🔍 About', callback_data='about')])
    return InlineKeyboardMarkup(rows + update_button(settings))


# ---------- file delivery ----------

_inflight = {}  # (bot_id, file_id) -> task: the same file asked twice at once is converted once


async def _convert(client, file_id):
    sent = await retry_flood(temp.BOT.send_cached_media, chat_id=CHANNEL, file_id=file_id)
    copy = await retry_flood(client.get_messages, CHANNEL, sent.id)
    if not copy or not copy.media:
        raise RuntimeError("PUBLIC_FILE_CHANNEL must be a public channel with the main bot as admin")
    return getattr(copy, copy.media.value).file_id


async def clone_file_id(client, file_id):
    """File ids differ per bot: pass the file through the public channel once, then remember it."""
    key = (client.me.id, file_id)
    known = FILE_IDS.get(key)
    if known:
        return known
    task = _inflight.get(key)
    if task is None:
        task = _inflight[key] = asyncio.ensure_future(_convert(client, file_id))
        task.add_done_callback(lambda _: _inflight.pop(key, None))
    FILE_IDS[key] = result = await asyncio.shield(task)
    return result


def caption_for(file):
    if file.get('caption'):
        return file['caption'][:1024]
    name = file.get('file_name') or ''
    words = [w for w in name.split() if not w.startswith(('[', '@'))]
    return f"{FILE_PREFIX} {html.escape(' '.join(words))}".strip()[:1024]


async def deliver(client, user_id, files, settings):
    """Send the files, then delete them after 10 minutes. Does not keep the handler waiting."""
    if not CHANNEL:
        return await client.send_message(user_id, "File delivery is not set up: the owner must set PUBLIC_FILE_CHANNEL (a public channel, main bot as admin).")
    markup = InlineKeyboardMarkup(update_button(settings)) if settings['update_channel_link'] else None
    limit = asyncio.Semaphore(4)

    async def prepare(file):
        async with limit:
            return await clone_file_id(client, file['file_id'])

    # every file is prepared at the same time, but each is sent the moment it is ready (in order)
    tasks = [asyncio.ensure_future(prepare(f)) for f in files]
    sent = []
    try:
        for file, task in zip(files, tasks):
            try:
                file_id = await task
                sent.append(await retry_flood(client.send_cached_media, chat_id=user_id, file_id=file_id,
                                              caption=caption_for(file), reply_markup=markup))
            except Exception:
                logger.exception("Could not send %s", file.get('file_name'))
    finally:
        for task in tasks:
            task.cancel()
    if not sent:
        return await client.send_message(user_id, "Sorry, I couldn't send that. Please try again later.")
    notice = await client.send_message(user_id, FILE_NOTICE)
    delete_later(600, *sent, edit=(notice, "<b>✅ Your files were deleted.</b>"))


async def send_shortlink(client, user_id, settings, start_arg, title):
    try:
        link = await asyncio.wait_for(get_clone_shortlink(f"https://telegram.me/{client.me.username}?start={start_arg}",
                                                          settings['url'], settings['api']), 15)
    except Exception:
        logger.exception("Shortlink failed")
        return await client.send_message(user_id, "The link service is not responding. Please try again later.")
    rows = [[InlineKeyboardButton('📂 Download now', url=link)]]
    if settings['tutorial']:
        rows.append([InlineKeyboardButton('❓ How to download', url=settings['tutorial'])])
    notice = await client.send_message(user_id, f"{title}\n\n🔗 {link}\n\n<i>This message is deleted in 20 minutes.</i>",
                                       reply_markup=InlineKeyboardMarkup(rows), link_preview_options=NO_PREVIEW)
    delete_later(1200, edit=(notice, "<b>✅ Your link was deleted.</b>"))


# ---------- /start ----------

async def remember_user(bot_id, user_id):
    try:
        await clonedb.add_user(bot_id, user_id)
    except Exception:
        logger.exception("Could not save user %s", user_id)  # the user is still served


@Client.on_message(filters.command("start") & filters.incoming)
async def start(client, message):
    me = client.me
    user = message.from_user
    private = message.chat.type == enums.ChatType.PRIVATE
    if user and private:  # the settings and the user record are fetched at the same time
        settings, _ = await asyncio.gather(bot_settings(client), remember_user(me.id, user.id))
    else:
        settings = await bot_settings(client)
    if not private or len(message.command) != 2:
        name = user.mention if user else html.escape(message.chat.title or "there")
        return await message.reply_text(script.CLONE_START_TXT.format(name, me.username, me.first_name),
                                        reply_markup=home_keyboard(client, settings, private))

    action, _, value = message.command[1].partition('_')
    shortlink = bool(settings['url'] and settings['api'])

    if action == 'allfiles' or action.startswith('sendfiles'):
        state = RESULTS.get((me.id, value))
        if not state or not state['files']:
            return await message.reply_text("This list has expired. Please search again.")
        if action != 'allfiles' and shortlink:
            return await send_shortlink(client, user.id, settings, f"allfiles_{value}", "<b>📦 Get all files in one click</b>")
        return await deliver(client, user.id, state['files'], settings)

    file_id = value if action in ('file', 'files', 'short') else message.command[1]
    file = await get_file_details(file_id)
    if not file:
        return await message.reply_text("<b>No such file exists.</b>")
    if shortlink and action in ('short', 'files'):
        title = f"<b>📕 {html.escape(file['file_name'])}\n🔗 Size: {get_size(file['file_size'])}</b>"
        return await send_shortlink(client, user.id, settings, f"file_{file_id}", title)
    await deliver(client, user.id, [file], settings)


# ---------- owner commands ----------

class Cancelled(Exception):
    pass


async def ask(client, chat_id, text):
    reply = await client.ask(chat_id, text, timeout=300)
    answer = (reply.text or "").strip()
    if not answer or answer.startswith('/'):
        raise Cancelled
    return answer


async def ask_link(client, chat_id, text):
    answer = await ask(client, chat_id, text + "\n\nSend <code>skip</code> to leave it empty.")
    if answer.lower() == 'skip':
        return None
    if not answer.startswith(('https://', 'http://')):
        raise ValueError("The link must start with https://")
    return answer


@Client.on_message(filters.command("settings") & filters.private & filters.incoming)
async def settings_cmd(client, message):
    if not await is_owner(client, message):
        return
    chat = message.chat.id
    try:
        async with asking(chat):
            url = await ask(client, chat, "<b>Send your shortlink domain (without https://)</b>\n\n/cancel to stop.")
            url = url.split('://')[-1].strip('/')
            api = await ask(client, chat, "<b>Send your API key</b>")
            checking = await message.reply_text("🔎 Checking your shortlink...")
            await asyncio.wait_for(Shortzy(api_key=api, base_site=url).convert('https://t.me/telegram'), 20)  # does it work?
            tutorial = await ask_link(client, chat, "<b>Send your 'how to open the link' video link</b>")
            channel = await ask_link(client, chat, "<b>Send your update channel link</b>")
    except Cancelled:
        return await message.reply_text("Cancelled. Nothing was changed.")
    except TIMEOUTS:
        return await message.reply_text("Timed out. Send /settings to start again.")
    except Exception as e:
        return await message.reply_text(f"<b>That didn't work:</b> <code>{html.escape(str(e))}</code>\n\nSend /settings to try again.")
    await db.update_bot(client.me.id, {'url': url, 'api': api, 'tutorial': tutorial, 'update_channel_link': channel})
    await message.reply_text("<b>✅ Settings saved.</b>")


@Client.on_message(filters.command("reset") & filters.private & filters.incoming)
async def reset_cmd(client, message):
    if not await is_owner(client, message):
        return
    await db.update_bot(client.me.id, {'url': None, 'api': None, 'tutorial': None, 'update_channel_link': None})
    await message.reply_text("<b>✅ Settings reset to default.</b>")


@Client.on_message(filters.command("stats") & filters.private & filters.incoming)
async def stats_cmd(client, message):
    users, files = await asyncio.gather(clonedb.total_users_count(client.me.id), file_db_stats())
    await message.reply_text(f"<b>📊 Stats\n\nTotal files: {sum(c for c, _ in files)}\nTotal users: {users}</b>")
