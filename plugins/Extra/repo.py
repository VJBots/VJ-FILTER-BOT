# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

from html import escape

from kurigram_compat import NO_PREVIEW
from pyrogram import Client, filters

from info import UPDATES_CHANNEL_LINK
from plugins.Extra.utils import http, arg_or_reply


@Client.on_message(filters.command("repo"))
async def git(bot, message):
    query = arg_or_reply(message)
    if not query:
        return await message.reply_text("No input found. Use <code>/repo name</code>")
    status = await message.reply_text("`Processing...`")
    try:
        async with http().get("https://api.github.com/search/repositories",
                              params={"q": query, "per_page": "1"}) as r:
            r.raise_for_status()
            items = (await r.json()).get("items")
    except Exception as e:
        return await status.edit_text(f"Error - {escape(str(e))}")
    if not items:
        return await status.edit_text("Repository not found")
    repo = items[0]
    text = "".join(f"<b>{label} :</b> <i>{escape(str(repo.get(key)))}</i>\n\n" for label, key in (
        ("Name", "name"), ("Full Name", "full_name"), ("Link", "html_url"),
        ("Fork Count", "forks_count"), ("Open Issues", "open_issues")))
    text += f"<b>Powered by : {UPDATES_CHANNEL_LINK}</b>\n\n"
    for label, key in (("Description", "description"), ("Language", "language"),
                       ("Size", "size"), ("Created At", "created_at")):
        if repo.get(key):
            text += f"<b>{label} :</b> <code>{escape(str(repo[key]))}</code>\n"
    if repo.get("archived"):
        text += "<b>This Project is Archived</b>"
    await status.edit_text(text, link_preview_options=NO_PREVIEW)
