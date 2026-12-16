"""Force subscribe for any number of channels / groups, each 'normal' or 'request' (join request)."""
import logging

from pyrogram import enums
from pyrogram.errors import UserNotParticipant
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from database.multi_db import MultiDatabase
from info import ADMINS

logger = logging.getLogger(__name__)
_db = MultiDatabase("JoinReqs", asynchronous=True)
_settings, _requests = _db["fsub_settings"], _db["fsub_requests"]
_chats = None   # {chat_id: mode}, loaded once
_links = {}     # (chat_id, mode) -> (title, link)


async def chats():
    global _chats
    if _chats is None:
        saved = await _settings.find_one({"_id": "list"})
        if saved:
            _chats = {int(c): m for c, m in saved["chats"].items()}
        else:
            _chats = {}
    return _chats


async def save():
    await _settings.update_one({"_id": "list"}, {"$set": {"chats": {str(c): m for c, m in _chats.items()}}}, upsert=True)


async def add_request(chat_id, user_id):
    key = f"{chat_id}:{user_id}"
    await _requests.update_one({"_id": key}, {"$setOnInsert": {"chat": chat_id, "user": user_id}}, upsert=True)


async def _requested(chat_id, user_id):
    return bool(await _requests.find_one({"_id": f"{chat_id}:{user_id}"}))


async def count_requests():
    return await _requests.count_documents({})


async def clear_requests():
    await _requests.delete_many({})


async def missing(bot, user_id):
    """[(chat_id, mode)] the user still has to join or send a request to."""
    left = []
    if user_id in ADMINS:
        return left
    for chat_id, mode in list((await chats()).items()):
        try:
            if mode == "request" and await _requested(chat_id, user_id):
                continue
            member = await bot.get_chat_member(chat_id, user_id)
            if member.status in (enums.ChatMemberStatus.LEFT, enums.ChatMemberStatus.BANNED) \
                    or getattr(member, "is_member", None) is False:
                left.append((chat_id, mode))
        except UserNotParticipant:
            left.append((chat_id, mode))
        except Exception as e:   # bot is not admin there: do not lock everyone out
            logger.warning("Force subscribe check failed for %s: %s", chat_id, e)
    return left


async def buttons(bot, left):
    rows = []
    for chat_id, mode in left:
        try:
            if (chat_id, mode) not in _links:
                title = (await bot.get_chat(chat_id)).title
                link = await bot.create_chat_invite_link(chat_id, creates_join_request=mode == "request")
                _links[(chat_id, mode)] = (title, link.invite_link)
            title, link = _links[(chat_id, mode)]
            word = "Request to join" if mode == "request" else "Join"
            rows.append([InlineKeyboardButton(f"{word} {title}", url=link)])
        except Exception as e:
            logger.warning("No invite link for %s: %s", chat_id, e)
    return rows


async def blocked(bot, message, start_data=None):
    """Show the join buttons in the bot PM. True means: stop here."""
    left = await missing(bot, message.from_user.id)
    rows = await buttons(bot, left) if left else []
    if not rows:
        return False
    if start_data:
        rows.append([InlineKeyboardButton("↻ Try again", url=f"https://t.me/{bot.me.username}?start={start_data}")])
    await bot.send_message(
        message.from_user.id,
        "<b>📢 Join all the channels / groups below first, then try again.</b>",
        reply_markup=InlineKeyboardMarkup(rows), parse_mode=enums.ParseMode.HTML)
    return True
