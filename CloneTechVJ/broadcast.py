# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01


# Clone Code Credit : YT - @Tech_VJ / TG - @VJ_Bots / GitHub - @VJBots

import asyncio
import logging
import time

from pyrogram import Client, filters
from pyrogram.errors import FloodWait, InputUserDeactivated, MessageNotModified, PeerIdInvalid, UserIsBlocked

from bg import spawn
from CloneTechVJ.cache import TIMEOUTS, asking
from CloneTechVJ.commands import is_owner
from CloneTechVJ.database.clone_bot_userdb import clonedb

logger = logging.getLogger(__name__)
RATE = 25          # messages per second: under Telegram's limit of about 30
IN_FLIGHT = 100    # sends running at the same time
_running = set()   # bot ids with a broadcast in progress


async def send_one(user_id, message, slow_down, removed):
    while True:
        try:
            await message.copy(chat_id=user_id)
            return 'success'
        except FloodWait as e:
            slow_down['until'] = max(slow_down['until'], time.monotonic() + e.value)  # new sends wait too
            await asyncio.sleep(e.value)
        except (InputUserDeactivated, UserIsBlocked, PeerIdInvalid):
            removed.append(user_id)  # only users who can never be reached are removed (all at once at the end)
            return 'removed'
        except Exception as e:
            logger.info("Broadcast to %s failed: %s", user_id, e)
            return 'failed'


async def safe_edit(status, text):
    """A failed progress update must never stop the broadcast."""
    try:
        await status.edit_text(text)
    except (MessageNotModified, FloodWait):
        pass
    except Exception as e:
        logger.info("Broadcast status not updated: %s", e)


async def run_broadcast(bot_id, message, status):
    counts = {'success': 0, 'removed': 0, 'failed': 0}
    slow_down = {'until': 0.0}
    removed = []
    started = shown = time.monotonic()
    gate = asyncio.Semaphore(IN_FLIGHT)
    tasks = set()

    def report(title):
        return (f"<b>{title}</b>\n\nDone: {sum(counts.values())}\nSuccess: {counts['success']}\n"
                f"Removed (blocked or deleted): {counts['removed']}\nFailed: {counts['failed']}")

    async def send(user_id):
        async with gate:
            counts[await send_one(user_id, message, slow_down, removed)] += 1

    try:
        users = await clonedb.get_user_ids(bot_id)  # read first, so removing users cannot disturb the cursor
        for user_id in users:
            task = asyncio.create_task(send(user_id))  # sends overlap: one slow user does not hold up the rest
            tasks.add(task)
            task.add_done_callback(tasks.discard)
            now = time.monotonic()
            if now - shown > 5:
                shown = now
                spawn(safe_edit(status, report(f"Broadcasting to {len(users)} users...")))
            await asyncio.sleep(max(1 / RATE, slow_down['until'] - now))
        await asyncio.gather(*list(tasks))
        await clonedb.delete_users(bot_id, removed)
        await safe_edit(status, report(f"Broadcast completed in {int(time.monotonic() - started)}s"))
    except Exception:
        logger.exception("Broadcast stopped")
        await asyncio.gather(*list(tasks), return_exceptions=True)
        await clonedb.delete_users(bot_id, removed)
        await safe_edit(status, report("Broadcast stopped because of an error"))
    finally:
        _running.discard(bot_id)


@Client.on_message(filters.command("broadcast") & filters.private & filters.incoming)
async def broadcast_cmd(client, message):
    if not await is_owner(client, message):
        return
    bot_id = client.me.id
    if bot_id in _running:
        return await message.reply_text("A broadcast is already running.")
    source = message.reply_to_message
    if not source:
        async with asking(message.chat.id):
            try:
                source = await client.ask(message.chat.id, "Now send me your broadcast message, or /cancel.", timeout=300)
            except TIMEOUTS:
                return await message.reply_text("Timed out.")
        if source.text and source.text.startswith('/'):
            return await message.reply_text("Cancelled.")
    if bot_id in _running:  # another /broadcast was started while this one waited for the message
        return await message.reply_text("A broadcast is already running.")
    _running.add(bot_id)
    status = await message.reply_text("Broadcast started...")
    spawn(run_broadcast(bot_id, source, status))  # runs in the background
