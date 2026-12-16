# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import asyncio, datetime, logging, time
from pyrogram import Client, filters
from database.users_chats_db import db
from info import ADMINS
from utils import broadcast_messages, broadcast_messages_group
        
logger = logging.getLogger(__name__)
BATCH = 20  # sent together; Telegram FloodWait is handled by the send helpers


async def _run(cursor, send, status, total, label):
    done = success = blocked = deleted = failed = 0
    start = last_edit = time.time()

    def summary(title):
        return (f"{title}\n\nTotal {label}: {total}\nCompleted: {done} / {total}\nSuccess: {success}\n"
                f"Blocked: {blocked}\nDeleted: {deleted}\nFailed: {failed}")

    async def flush(batch):
        nonlocal done, success, blocked, deleted, failed, last_edit
        results = await asyncio.gather(*(send(item) for item in batch), return_exceptions=True)
        for result in results:
            done += 1
            ok, why = result if isinstance(result, tuple) else (False, "Error")
            if ok:
                success += 1
            elif why == "Blocked":
                blocked += 1
            elif why == "Deleted":
                deleted += 1
            else:
                failed += 1
        if time.time() - last_edit > 10:
            last_edit = time.time()
            try:
                await status.edit(summary("Broadcast in progress"))
            except Exception as e:
                logger.warning(e)

    batch = []
    async for item in cursor:
        batch.append(item)
        if len(batch) == BATCH:
            await flush(batch)
            batch = []
    if batch:
        await flush(batch)
    taken = datetime.timedelta(seconds=int(time.time() - start))
    await status.edit(summary(f"Broadcast Completed in {taken}"))


@Client.on_message(filters.command("broadcast") & filters.user(ADMINS))
async def pm_broadcast(bot, message):
    b_msg = await bot.ask(chat_id=message.from_user.id, text="Now Send Me Your Broadcast Message")
    if b_msg.text == "/cancel":
        return await message.reply_text("Broadcast cancelled.")
    status = await message.reply_text('Broadcasting your messages...')
    await _run(await db.get_all_users(), lambda user: broadcast_messages(int(user['id']), b_msg),
               status, await db.total_users_count(), "Users")


@Client.on_message(filters.command("grp_broadcast") & filters.user(ADMINS))
async def broadcast_group(bot, message):
    b_msg = await bot.ask(chat_id=message.from_user.id, text="Now Send Me Your Broadcast Message")
    if b_msg.text == "/cancel":
        return await message.reply_text("Broadcast cancelled.")
    status = await message.reply_text('Broadcasting your messages To Groups...')
    await _run(await db.get_all_chats(), lambda group: broadcast_messages_group(int(group['id']), b_msg),
               status, await db.total_chat_count(), "Groups")
