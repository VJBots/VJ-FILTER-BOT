# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import logging

from pyrogram import enums

from database._mongo import (run, upsert_filter, lookup_filter, filter_names,
                             remove_filter, clear_filters, count_filters_in)
from database.multi_db import MultiDatabase
from info import DATABASE_NAME

logger = logging.getLogger(__name__)

mydb = MultiDatabase(DATABASE_NAME)


async def add_filter(grp_id, text, reply_text, btn, file, alert):
    try:
        await run(upsert_filter, mydb, grp_id, text, reply_text, btn, file, alert)
    except Exception:
        logger.exception("Could not save the filter")


async def find_filter(group_id, name):
    try:
        return await run(lookup_filter, mydb, group_id, name)
    except Exception:
        logger.exception("Could not read the filter")
        return None, None, None, None


async def get_filters(group_id):
    try:
        return await run(filter_names, mydb, group_id)
    except Exception:
        logger.exception("Could not list the filters")
        return []


async def delete_filter(message, text, group_id):
    if await run(remove_filter, mydb, group_id, text):
        await message.reply_text(f"'`{text}`'  deleted. I'll not respond to that filter anymore.",
                                 quote=True, parse_mode=enums.ParseMode.MARKDOWN)
    else:
        await message.reply_text("Couldn't find that filter!", quote=True)


async def del_all(message, group_id, title):
    try:
        removed = await run(clear_filters, mydb, group_id)
    except Exception:
        logger.exception("Could not remove the filters")
        return await message.edit_text("Couldn't remove all filters from group!")
    await message.edit_text(f"All filters from {title} has been removed" if removed
                            else f"Nothing to remove in {title}!")


async def count_filters(group_id):
    return await run(count_filters_in, mydb, group_id)
