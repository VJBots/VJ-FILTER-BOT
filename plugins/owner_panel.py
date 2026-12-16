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

from plugins.fsub_admin import add_chat, panel
import info
import panel_store
from settings_info import SECTIONS
from database.ia_filterdb import file_db_stats
from database.multi_db import used_mb
from database.users_chats_db import db
from kurigram_compat import ListenerTimeout

GROUPS = {section: {name: item[0] for name, item in items.items()} for section, items in SECTIONS.items()}
KINDS = {name: kind for names in GROUPS.values() for name, kind in names.items()}
INFO = {name: item[1:] for items in SECTIONS.values() for name, item in items.items()}  # title, explanation, example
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
    rows += [[Button("📢 Force subscribe", callback_data="pnl:fsub")]]
    rows += [[Button("📊 Stats", callback_data="pnl:stats"), Button("🗄 Databases", callback_data="pnl:dbs")],
             [Button("🔄 Restart to apply", callback_data="pnl:restart")],
             [Button("✖️ Close", callback_data="pnl:close")]]
    return "<b>👑 Owner Panel</b>\n\n<blockquote>💾 Changes are saved at once\n🔄 They work after a restart</blockquote>", Markup(rows)


def group_page(group):
    """Like the force subscribe page: one row per setting, showing its name and state."""
    rows = []
    for name, kind in GROUPS[group].items():
        title = INFO[name][0]
        if kind == "bool":
            on = is_on(name)
            rows.append([Button(f"{title}: {'ON' if on else 'OFF'}", callback_data=f"pnl:t:{name}",
                                style=enums.ButtonStyle.SUCCESS if on else enums.ButtonStyle.DANGER)])
            rows.append([Button("ℹ️ Info", callback_data=f"pnl:v:{name}")])  # own row so the title is never cut
        else:
            state = "Set" if str(current(name)).strip() else "Empty"
            rows.append([Button(f"{title}: {state}", callback_data=f"pnl:v:{name}", style=enums.ButtonStyle.PRIMARY)])
    text = f"<b>{group}</b>\n\nTap ON / OFF to switch. Tap ℹ️ or a name to read what it does.\n🔄 Restart to apply changes."
    pending = [INFO[n][0] for n, k in GROUPS[group].items() if k == "bool" and is_on(n) != bool(getattr(info, n, False))]
    if pending:
        text += "\n\n<b>Waiting for restart:</b> " + ", ".join(pending)
    return text, Markup(rows + [back()])


def value_page(name):
    title, explanation, example = INFO[name]
    group = next(g for g, names in GROUPS.items() if name in names)
    text = f"<b>{title}</b>\nVariable: <code>{name}</code>\n\n<blockquote>{html.escape(explanation)}</blockquote>\n"
    if KINDS[name] == "bool":
        on = is_on(name)
        text += f"Now: <b>{'ON' if on else 'OFF'}</b>"
        first = [Button("Turn OFF" if on else "Turn ON", callback_data=f"pnl:ti:{name}")]
    else:
        value = str(current(name))
        if not value:
            shown = "default / empty"
        elif KINDS[name] in SECRET_KINDS:
            shown = "•••• (hidden)"
        else:
            shown = value[:1000]
        text += f"Now: <code>{html.escape(shown)}</code>"
        if example:
            text += f"\nExample: <code>{html.escape(example)}</code>"
        first = [Button("✏️ Change", callback_data=f"pnl:e:{name}")]
    first.append(Button("↩️ Reset", callback_data=f"pnl:r:{name}"))
    return text, Markup([first, back(f"pnl:g:{group}")])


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
        elif action in ("fsub", "fsubadd"):
            note = "Tap a name to switch Normal / Join request. No restart needed."
            if action == "fsubadd":
                await query.answer()
                reply = await ask_owner(client, chat_id, "Send the channel / group ID, like <code>-100123456789</code>.\n"
                                                         "Make me admin there first.")
                if reply:
                    try:
                        await add_chat(client, int(reply.text.strip()), args[0])
                        note = "✅ Added."
                    except Exception as e:
                        note = f"❌ Failed. Check the ID and my admin rights.\n<code>{html.escape(str(e))}</code>"
            text = f"<b>📢 Force subscribe</b>\n\n{note}"
            if action == "fsubadd":
                await client.send_message(chat_id, text, reply_markup=await panel(client, True))
            else:
                page = text, await panel(client, True)
        elif action == "g":
            page = group_page(args[0])
        elif action == "v":
            page = value_page(args[0])
        elif action in ("t", "ti"):  # t: from the section list, ti: from the info page
            name = args[0]
            await save(name, "False" if is_on(name) else "True")
            page = value_page(name) if action == "ti" else group_page(next(g for g, n in GROUPS.items() if name in n))
        elif action == "r":
            await save(args[0], None)
            page = value_page(args[0])
        elif action == "e":
            name = args[0]
            await query.answer()
            reply = await ask_owner(client, chat_id, f"<b>{INFO[name][0]}</b> (<code>{name}</code>)\n{html.escape(INFO[name][1])}\n\nSend the new value.\n"
                                                     "Send <code>none</code> to leave it empty.")
            if reply:
                try:
                    value = check(KINDS[name], reply.text)
                    if not value and name in ("API_ID", "API_HASH", "BOT_TOKEN", "LOG_CHANNEL", "FILE_CHANNELS", "ADMINS", "OWNER_ID"):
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
