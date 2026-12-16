"""/forcesub in the bot PM (bot admins): add, remove and set normal / join request for each chat."""
import html

from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

import fsub
from info import ADMINS, OWNER_ID

HELP = ("<b>Force subscribe</b>\n\n<code>/forcesub add -100123456789</code> (normal)\n"
        "<code>/forcesub add -100123456789 request</code> (join request)\n"
        "<code>/forcesub remove -100123456789</code>\n\n"
        "Make the bot admin with invite link permission first. Tap a name below to switch its mode.")


async def add_chat(client, chat_id, mode):
    """Check the bot can make invite links there, then save it."""
    chat = await client.get_chat(chat_id)
    await client.create_chat_invite_link(chat.id, creates_join_request=mode == "request")
    (await fsub.chats())[chat.id] = mode
    await fsub.save()


async def panel(client, owner=False):
    rows = []
    for chat_id, mode in (await fsub.chats()).items():
        try:
            title = (await client.get_chat(chat_id)).title
        except Exception:
            title = str(chat_id)
        label = "Join request" if mode == "request" else "Normal"
        rows.append([InlineKeyboardButton(f"{title}: {label}", callback_data=f"fsm#mode#{chat_id}"),
                     InlineKeyboardButton("✖️ Remove", callback_data=f"fsm#del#{chat_id}")])
    if owner:
        rows.append([InlineKeyboardButton("➕ Add normal", callback_data="pnl:fsubadd:normal"),
                     InlineKeyboardButton("➕ Add join request", callback_data="pnl:fsubadd:request")])
        rows.append([InlineKeyboardButton("⬅️ Back", callback_data="pnl:home")])
    return InlineKeyboardMarkup(rows) if rows else None


@Client.on_message(filters.command("forcesub") & filters.private & filters.user(ADMINS))
async def forcesub_command(client, message):
    args = message.command[1:]
    current = await fsub.chats()
    if len(args) >= 2 and args[0] in ("add", "remove"):
        try:
            if args[0] == "remove":
                if current.pop(int(args[1]), None) is None:
                    return await message.reply_text("That chat is not in the list.")
            else:
                await add_chat(client, int(args[1]), "request" if args[-1].lower() == "request" else "normal")
            await fsub.save()
        except Exception as e:
            return await message.reply_text(
                f"Failed. Check the ID and that the bot is admin there.\n<code>{html.escape(str(e))}</code>")
    await message.reply_text(HELP, reply_markup=await panel(client))


@Client.on_callback_query(filters.regex(r"^fsm#"))
async def fsub_buttons(client, query):
    if query.from_user.id not in ADMINS:
        return await query.answer("Only bot admins can do this!", show_alert=True)
    _, action, chat_id = query.data.split("#")
    current, chat_id = await fsub.chats(), int(chat_id)
    if chat_id in current:
        if action == "del":
            del current[chat_id]
        else:
            current[chat_id] = "normal" if current[chat_id] == "request" else "request"
        await fsub.save()
    await query.answer("Saved")
    await query.message.edit_reply_markup(await panel(client, query.from_user.id == OWNER_ID))


@Client.on_message(filters.command("totalrequests") & filters.private & filters.user(ADMINS))
async def total_requests(client, message):
    await message.reply_text(f"Total Requests: {await fsub.count_requests()}")


@Client.on_message(filters.command("purgerequests") & filters.private & filters.user(ADMINS))
async def purge_requests(client, message):
    await fsub.clear_requests()
    await message.reply_text("Purged All Requests.")
