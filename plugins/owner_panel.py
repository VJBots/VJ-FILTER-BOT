"""Owner panel: /panel, or the button under /start. Only OWNER_ID, only in private chat."""

import asyncio
import html
import os
import re
import sys
from datetime import datetime
from urllib.parse import urlsplit

import aiohttp
from pymongo import MongoClient
from pyrogram import Client, enums, filters
from pyrogram.errors import MessageNotModified
from pyrogram.types import InlineKeyboardButton as Button, InlineKeyboardMarkup as Markup

import info
import panel_store
from database.ia_filterdb import file_db_stats
from database.multi_db import used_mb
from database.users_chats_db import db
from kurigram_compat import ListenerTimeout

# name -> kind.  bool / int / ids / id / duration / secret / text
GROUPS = {
    "Features": "CLONE_MODE:bool STREAM_MODE:bool PREMIUM_MODE:bool REFERRAL_MODE:bool VERIFY:bool SHORTLINK_MODE:bool "
                "PM_SEARCH:bool AUTO_FFILTER:bool AI_SPELL_CHECK:bool SPELL_CHECK_REPLY:bool AUTO_DELETE:bool "
                "MELCOW_NEW_USERS:bool RENAME_MODE:bool AUTO_APPROVE_MODE:bool PUBLIC_FILE_STORE:bool "
                "PROTECT_CONTENT:bool USE_CAPTION_FILTER:bool NO_RESULTS_MSG:bool REQUEST_TO_JOIN_MODE:bool "
                "TRY_AGAIN_BTN:bool TMDB:bool LONG_TMDB_DESCRIPTION:bool IS_TUTORIAL:bool BUTTON_MODE:bool MAX_BTN:bool",
    "Channels": "ADMINS:ids AUTH_USERS:ids LOG_CHANNEL:id CHANNELS:ids AUTH_CHANNEL:id REQST_CHANNEL:id "
                "INDEX_REQ_CHANNEL:id SUPPORT_CHAT_ID:id FILE_STORE_CHANNEL:ids DELETE_CHANNELS:ids "
                "PUBLIC_FILE_CHANNEL:text OWNER_ID:id",
    "Branding": "PICS:text OWNER_LNK:text CHNL_LNK:text GRP_LNK:text SUPPORT_CHAT:text FILE_PREFIX:text MSG_ALRT:text "
                "CUSTOM_FILE_CAPTION:text BATCH_FILE_CAPTION:text TMDB_TEMPLATE:text",
    "Payments": "PAYMENT_QR:text PAYMENT_TEXT:text REFERAL_COUNT:int REFERAL_PREMEIUM_TIME:reward",
    "Links": "URL:text VERIFY_SHORTLINK_URL:text VERIFY_SHORTLINK_API:secret VERIFY_TUTORIAL:text VERIFY_TIME:duration "
             "SHORTLINK_URL:text SHORTLINK_API:secret TUTORIAL:text TMDB_API_KEY:secret",
    "Advanced": "BOT_TOKEN:token API_ID:int API_HASH:secret SESSION:text DATABASE_NAME:text COLLECTION_NAME:text DB_LIMIT_MB:int "
                "CACHE_TIME:int MAX_B_TN:int MAX_LIST_ELM:int PORT:int SLEEP_THRESHOLD:int PING_INTERVAL:int",
}
GROUPS = {group: dict(item.split(":") for item in text.split()) for group, text in GROUPS.items()}
KINDS = {name: kind for names in GROUPS.values() for name, kind in names.items()}
# the two settings are read by different parsers, which accept different units
SECRET_KINDS = ("secret", "token")  # never shown, and the message that carried them is deleted
DURATIONS = {"duration": r"[1-9]\d*(min|m|hours?|h|days?|d)", "reward": r"[1-9]\d*(min|hour|day|month|year)"}
DB_KINDS = {"main": "DATABASE_URIS", "file": "FILE_DB_URIS"}
owner = filters.private & filters.user(info.OWNER_ID)


def running(name):
    """The value the bot uses right now (including the built-in default), as text."""
    value = getattr(info, name, None)
    if isinstance(value, (list, tuple)):
        value = " ".join(str(v) for v in value)
    return "" if value is None else str(value)


def current(name):
    """The value that will be used after a restart: saved here, else env / config.py, else the built-in default."""
    values = panel_store.saved()
    if name in values:
        return values[name]
    value = panel_store.base.get(name)
    if value is None or str(value).strip() == "":
        return running(name)
    return value


def is_on(name):
    value = current(name)
    if value is None or str(value).strip() == "":
        return bool(getattr(info, name, False))
    return str(value).strip().lower() in ("1", "true", "yes", "on", "y")


def check(kind, text):
    """The value to save, or ValueError."""
    text = text.strip()
    if text.lower() == "none":
        return ""
    if kind == "token" and not re.fullmatch(r"\d{6,}:[\w-]{30,}", text):
        raise ValueError("that is not a bot token (it looks like 123456:ABC-DEF...)")
    if kind == "int":
        return str(int(text))
    if kind == "id":
        return str(int(text))
    if kind == "ids":
        return " ".join(str(int(part)) for part in text.split())
    if kind in DURATIONS and not re.fullmatch(DURATIONS[kind], text):
        raise ValueError("use a value like 30min, 10hour or 1day")
    return text


def back(data="pnl:home"):
    return [Button("⬅️ Back", callback_data=data)]


def home():
    rows = [[Button(group, callback_data=f"pnl:g:{group}")] for group in GROUPS]
    rows += [[Button("📊 Stats", callback_data="pnl:stats"), Button("🗄 Databases", callback_data="pnl:dbs")],
             [Button("🔄 Restart to apply", callback_data="pnl:restart")],
             [Button("✖️ Close", callback_data="pnl:close")]]
    return "<b>👑 Owner Panel</b>\n\n<blockquote>💾 Changes are saved at once\n🔄 They work after a restart</blockquote>", Markup(rows)


def group_page(group):
    buttons = []
    for name, kind in GROUPS[group].items():
        if kind == "bool":
            on = is_on(name)
            buttons.append(Button(f"{'✅' if on else '❌'} {name}", callback_data=f"pnl:t:{name}",
                                  style=enums.ButtonStyle.SUCCESS if on else enums.ButtonStyle.DANGER))
        else:
            buttons.append(Button(name, callback_data=f"pnl:v:{name}", style=enums.ButtonStyle.PRIMARY))
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    text = f"<b>⚙️ {group}</b>"
    pending = [n for n, k in GROUPS[group].items() if k == "bool" and is_on(n) != bool(getattr(info, n, False))]
    if pending:
        text += "\n\n🔄 Waiting for a restart: " + ", ".join(f"<code>{n}</code>" for n in pending)
    return text, Markup(rows + [back()])


def value_page(name):
    value = current(name)
    if value is None or value == "":
        shown = "default / empty"
    elif KINDS[name] in SECRET_KINDS:
        shown = "•••• (hidden)"
    else:
        shown = str(value)[:1000]
    group = next(g for g, names in GROUPS.items() if name in names)
    rows = [[Button("✏️ Change", callback_data=f"pnl:e:{name}"), Button("↩️ Reset", callback_data=f"pnl:r:{name}")],
            back(f"pnl:g:{group}")]
    return f"<b>{name}</b>\n\n<code>{html.escape(shown)}</code>", Markup(rows)


def host(url):
    try:
        return urlsplit(url).netloc.rsplit("@", 1)[-1][:60]
    except ValueError:
        return "?"


def db_page():
    added = panel_store.saved()
    text, rows = "<b>🗄 Databases</b>\n", []
    for label, key in DB_KINDS.items():
        extra = panel_store.split_urls(added.get(key))
        urls = panel_store.split_urls(f"{panel_store.base.get(key, '')} {added.get(key, '')}")
        text += f"\n<b>{label.title()}</b>\n"
        text += "".join(f"{i}. <code>{html.escape(host(u))}</code>\n" for i, u in enumerate(urls, 1))
        rows.append([Button(f"➕ Add {label} database", callback_data=f"pnl:add:{label}",
                            style=enums.ButtonStyle.SUCCESS)])
        rows += [[Button(f"Remove {label}: {host(u)}", callback_data=f"pnl:rm:{label}:{i}",
                         style=enums.ButtonStyle.DANGER)] for i, u in enumerate(extra)]
    text += "\nOnly databases added here can be removed. Their data is hidden while they are removed."
    return text, Markup(rows + [back()])


async def stats_page():
    premium = await db.users.count_documents({"expiry_time": {"$gt": datetime.now()}})
    text = (f"<b>📊 Stats</b>\n\nUsers: <code>{await db.total_users_count()}</code>\n"
            f"Groups: <code>{await db.total_chat_count()}</code>\n"
            f"Premium users: <code>{premium}</code>\n"
            f"Banned users: <code>{len((await db.get_banned())[0])}</code>\n"
            f"Clone bots: <code>{await db.bot.count_documents({})}</code>\n")
    files = await file_db_stats()
    text += f"Files: <code>{sum(count for count, _ in files)}</code>\n\n<b>Storage used</b> (limit {info.DB_LIMIT_MB:g} MB each)\n"
    for i in range(len(info.DATABASE_URIS)):
        try:
            text += f"Main {i + 1}: <code>{await asyncio.to_thread(used_mb, i):.2f} MB</code>\n"
        except Exception:
            text += f"Main {i + 1}: <code>not reachable</code>\n"
    for i, (count, size) in enumerate(files, 1):
        text += f"File {i}: <code>{size:.2f} MB</code> ({count} files)\n"
    return text, Markup([[Button("🔄 Refresh", callback_data="pnl:stats")], back()])


def ping(url):
    client = MongoClient(url, serverSelectionTimeoutMS=10000)
    try:
        client.admin.command("ping")
    finally:
        client.close()


async def bot_username(token):
    """The username of the bot this token belongs to; ValueError when Telegram does not accept it."""
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as http:
            async with http.get(f"https://api.telegram.org/bot{token}/getMe") as response:
                data = await response.json()
    except Exception as e:
        raise ValueError(f"could not reach Telegram to check the token ({type(e).__name__})")
    if not data.get("ok"):
        raise ValueError("Telegram does not accept this token")
    return data["result"].get("username", "?")


async def save(name, value):
    """panel_store.change talks to MongoDB, so it runs in a thread and never freezes the bot."""
    await asyncio.to_thread(panel_store.change, name, value)


async def ask_owner(client, chat_id, text):
    try:
        reply = await client.ask(chat_id, text + "\n\n/cancel to stop.", timeout=180, user_id=info.OWNER_ID)
    except ListenerTimeout:
        return None
    if not reply.text or reply.text.startswith("/"):
        return None
    return reply


async def forget(message):
    try:
        await message.delete()  # it held a password or key
    except Exception:
        pass


@Client.on_message(filters.command(["panel", "owner"]) & owner)
async def panel_command(client, message):
    text, markup = home()
    await message.reply_text(text, reply_markup=markup)


@Client.on_callback_query(filters.regex(r"^pnl:"), group=-2)
async def panel_buttons(client, query):
    message = query.message
    if query.from_user.id != info.OWNER_ID or message.chat.type != enums.ChatType.PRIVATE:
        await query.answer("Only the owner can use this.", show_alert=True)
        return query.stop_propagation()
    _, action, *args = query.data.split(":")
    chat_id = message.chat.id
    page = None
    try:
        if action == "close":
            await message.delete()
        elif action == "home":
            page = home()
        elif action == "g":
            page = group_page(args[0])
        elif action == "v":
            page = value_page(args[0])
        elif action == "t":
            name = args[0]
            await save(name, "False" if is_on(name) else "True")
            page = group_page("Features")
        elif action == "r":
            await save(args[0], None)
            page = value_page(args[0])
        elif action == "e":
            name = args[0]
            await query.answer()
            reply = await ask_owner(client, chat_id, f"Send the new value of <code>{name}</code>.\n"
                                                     "Send <code>none</code> to leave it empty.")
            if reply:
                try:
                    value = check(KINDS[name], reply.text)
                    if not value and name in ("API_ID", "API_HASH", "BOT_TOKEN", "LOG_CHANNEL", "CHANNELS", "ADMINS", "OWNER_ID"):
                        raise ValueError("this one is required")
                    note = ""
                    if KINDS[name] == "token":
                        note = f" (bot @{await bot_username(value)})"
                    await save(name, value)
                    await reply.reply_text(f"✅ <code>{name}</code> saved{note}. Restart to apply.")
                except ValueError as e:
                    await reply.reply_text(f"❌ Not saved: {html.escape(str(e))}")
                if KINDS[name] in SECRET_KINDS:
                    await forget(reply)
                text, markup = value_page(name)
                await client.send_message(chat_id, text, reply_markup=markup)
        elif action == "dbs":
            page = db_page()
        elif action == "add":
            key = DB_KINDS[args[0]]
            await query.answer()
            reply = await ask_owner(client, chat_id, f"Send the MongoDB URL of the new {args[0]} database.")
            if reply:
                url = reply.text.strip()
                await forget(reply)
                known = panel_store.split_urls(f"{panel_store.base.get(key, '')} {panel_store.saved().get(key, '')}")
                if not url.startswith(("mongodb://", "mongodb+srv://")) or len(url.split()) != 1 or "," in url:
                    result = "❌ Send one mongodb:// or mongodb+srv:// URL."
                elif url in known:
                    result = "❌ That database is already added."
                else:
                    try:
                        await asyncio.to_thread(ping, url)
                        await save(key, f"{panel_store.saved().get(key, '')} {url}".strip())
                        result = "✅ Database added. Restart to apply."
                    except Exception as e:  # the message of a connection error can contain the URL
                        result = f"❌ Could not connect ({type(e).__name__}). Not saved."
                await client.send_message(chat_id, result, reply_markup=Markup([back("pnl:dbs")]))
        elif action == "rm":
            rows = [[Button("Yes, remove", callback_data=f"pnl:rmyes:{args[0]}:{args[1]}")], back("pnl:dbs")]
            page = "Remove this database? Its data stays in MongoDB but the bot will not see it.", Markup(rows)
        elif action == "rmyes":
            key = DB_KINDS[args[0]]
            extra = panel_store.split_urls(panel_store.saved().get(key))
            if int(args[1]) < len(extra):
                extra.pop(int(args[1]))
                await save(key, " ".join(extra) or None)
            page = db_page()
        elif action == "stats":
            await query.answer("Loading…")
            page = await stats_page()
        elif action == "restart":
            await message.edit_text("🔄 Restarting… send /panel in a minute.")
            await asyncio.sleep(1)
            os.execv(sys.executable, [sys.executable] + sys.argv)
        if page:
            if message.text:
                await message.edit_text(page[0], reply_markup=page[1])
            else:  # the /start message is a photo, which has no text to edit
                await message.reply_text(page[0], reply_markup=page[1])
    except MessageNotModified:
        pass
    except RuntimeError as e:
        await client.send_message(chat_id, f"❌ {html.escape(str(e))}")
    try:
        await query.answer()
    except Exception:
        pass
    query.stop_propagation()
