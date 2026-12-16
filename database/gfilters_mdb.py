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


async def add_gfilter(gfilters, text, reply_text, btn, file, alert):
    try:
        await run(upsert_filter, mydb, gfilters, text, reply_text, btn, file, alert)
    except Exception:
        logger.exception("Could not save the gfilter")


async def find_gfilter(gfilters, name):
    try:
        return await run(lookup_filter, mydb, gfilters, name)
    except Exception:
        logger.exception("Could not read the gfilter")
        return None, None, None, None


async def get_gfilters(gfilters):
    try:
        return await run(filter_names, mydb, gfilters)
    except Exception:
        logger.exception("Could not list the gfilters")
        return []


async def delete_gfilter(message, text, gfilters):
    if await run(remove_filter, mydb, gfilters, text):
        await message.reply_text(f"'`{text}`'  deleted. I'll not respond to that gfilter anymore.",
                                 quote=True, parse_mode=enums.ParseMode.MARKDOWN)
    else:
        await message.reply_text("Couldn't find that gfilter!", quote=True)


async def del_allg(message, gfilters):
    try:
        removed = await run(clear_filters, mydb, gfilters)
    except Exception:
        logger.exception("Could not remove the gfilters")
        return await message.edit_text("Couldn't remove all gfilters !")
    await message.edit_text("All gfilters has been removed !" if removed else "Nothing to Remove !")


async def count_gfilters(gfilters):
    return await run(count_filters_in, mydb, gfilters)
