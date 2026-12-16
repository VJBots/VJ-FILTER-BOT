# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import logging
from kurigram_compat import small_caps
from pyrogram import Client
from pyrogram.errors.exceptions.bad_request_400 import QueryIdInvalid
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, InlineQueryResultCachedDocument, InlineQuery
try:  # newer Kurigram versions replaced switch_pm_text / switch_pm_parameter with a button object
    from pyrogram.types import InlineQueryResultsButton
except ImportError:
    InlineQueryResultsButton = None
from database.ia_filterdb import get_search_results
from utils import is_subscribed, get_size, temp
from info import CACHE_TIME, AUTH_USERS, AUTH_CHANNEL, CUSTOM_FILE_CAPTION

logger = logging.getLogger(__name__)
cache_time = 0 if AUTH_USERS or AUTH_CHANNEL else CACHE_TIME
FILE_FOLDER = "📁"  # pyrogram.emoji does not exist in Kurigram
CROSS_MARK = "❌"


async def reply(query, results, text, parameter, **kwargs):
    """Answer an inline query with a "switch to PM" button, on any Kurigram version."""
    try:
        return await query.answer(results=results, switch_pm_text=text, switch_pm_parameter=parameter, **kwargs)
    except TypeError:  # this version has no switch_pm_* arguments (nothing was sent yet)
        if InlineQueryResultsButton is None:
            return await query.answer(results=results, **kwargs)
        return await query.answer(results=results, button=InlineQueryResultsButton(text=text, start_parameter=parameter), **kwargs)

async def inline_users(query: InlineQuery):
    if AUTH_USERS:
        if query.from_user and query.from_user.id in AUTH_USERS:
            return True
        else:
            return False
    if query.from_user and query.from_user.id not in temp.BANNED_USERS:
        return True
    return False

@Client.on_inline_query()
async def answer(bot, query):
    """Show search results for given inline query"""
    if not await inline_users(query):
        await reply(query, [], small_caps('okDa'), "hehe", cache_time=0)
        return

    if AUTH_CHANNEL and not await is_subscribed(bot, query):
        await reply(query, [], small_caps('You have to subscribe my channel to use the bot')[:64], "subscribe", cache_time=0)
        return

    results = []
    if '|' in query.query:
        string, file_type = query.query.split('|', maxsplit=1)
        string = string.strip()
        file_type = file_type.strip().lower()
    else:
        string = query.query.strip()
        file_type = None

    try:
        offset = max(int(query.offset or 0), 0)
    except ValueError:
        offset = 0
    reply_markup = get_reply_markup(query=string)
    files, next_offset, total = await get_search_results(None, string, file_type=file_type, max_results=10, offset=offset)
    string = string[:40]  # keeps the switch-PM text under Telegram's limit

    for file in files:
        title=file['file_name'] or 'file'
        size=get_size(file['file_size'])
        f_caption=file['caption']
        if CUSTOM_FILE_CAPTION:
            try:
                f_caption=CUSTOM_FILE_CAPTION.format(file_name= '' if title is None else title, file_size='' if size is None else size, file_caption='' if f_caption is None else f_caption)
            except Exception as e:
                logger.exception(e)
        if f_caption is None:
            f_caption = f"{file['file_name']}"
        results.append(
            InlineQueryResultCachedDocument(
                title=title,
                document_file_id=file['file_id'],
                caption=f_caption,
                description=f'Size: {size}',
                reply_markup=reply_markup
            )
        )

    if results:
        switch_pm_text = f"{FILE_FOLDER} Results - {total}"
        if string:
            switch_pm_text += f" for {string}"
        try:
            await reply(query, results, small_caps(switch_pm_text)[:64], "start",
                        is_personal=True, cache_time=cache_time, next_offset=str(next_offset))
        except QueryIdInvalid:
            pass
        except Exception as e:
            logging.exception(str(e))
    else:
        switch_pm_text = f'{CROSS_MARK} No results'
        if string:
            switch_pm_text += f' for "{string}"'

        try:
            await reply(query, [], small_caps(switch_pm_text)[:64], "okay", is_personal=True, cache_time=cache_time)
        except QueryIdInvalid:
            pass


def get_reply_markup(query):
    buttons = [[
        InlineKeyboardButton('Search again', switch_inline_query_current_chat=query)
    ]]
    return InlineKeyboardMarkup(buttons)


