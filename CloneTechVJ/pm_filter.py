# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01


# Clone Code Credit : YT - @Tech_VJ / TG - @VJ_Bots / GitHub - @VJBots

import asyncio
import difflib
import html
import logging
import math
import re
import time
from datetime import date

from kurigram_compat import NO_PREVIEW
from pyrogram import Client, filters, enums
from pyrogram.errors import MessageNotModified
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bg import delete_later
from CloneTechVJ.cache import RESULTS, SPELLING, is_asking
from CloneTechVJ.commands import bot_settings, home_keyboard
from CloneTechVJ.help import CLONE_HELP_TXT
from database.ia_filterdb import get_file_details, get_search_results
from info import LANGUAGES, QUALITIES, SEASONS, EPISODES, BUTTONS_PER_PAGE
from Script import script
from utils import get_size, get_poster, get_settings, temp

logger = logging.getLogger(__name__)

PAGE = max(int(BUTTONS_PER_PAGE), 1)
SCAN_LIMIT = 300  # results checked when filtering by season or episode
OPTIONS = {
    'language': LANGUAGES,
    'quality': QUALITIES,
    'year': [str(y) for y in range(date.today().year, 1990, -1)],
    'season': SEASONS,
    'episode': EPISODES,
}
_FILLER = re.compile(
    r"\b(pl(ease|z+|s)|send|snd|give|gib|movies?|new|latest|bro|bruh|find|dubbed|link|film|"
    r"full|upload|print|file|series|with\s+subtitles?)\b", re.IGNORECASE)


def clean_query(text):
    words = re.sub(r"[-:.]", " ", _FILLER.sub(" ", text.lower()))
    return " ".join(words.split())


# ---------- searching ----------

async def fetch(state, offset=0):
    """(files of one page, total) for the search plus its chosen filters."""
    chosen = state['filters']
    query = " ".join([state['base']] + [chosen[k] for k in ('language', 'quality', 'year') if k in chosen])
    patterns = []
    if 'season' in chosen:
        number = int(chosen['season'].split()[-1])
        patterns.append(re.compile(rf"(?<![a-z0-9])(s|season[\s._-]*)0?{number}(?!\d)", re.I))
    if 'episode' in chosen:
        number = int(chosen['episode'][1:])
        patterns.append(re.compile(rf"(?<![a-z])(e|ep|episode)[\s._-]*0?{number}(?!\d)", re.I))
    if not patterns:
        files, _, total = await get_search_results(state['chat'], query, offset=offset, max_results=PAGE)
        return files, total
    files, _, _ = await get_search_results(state['chat'], query, offset=0, max_results=SCAN_LIMIT)
    matches = [f for f in files if all(p.search(f['file_name']) for p in patterns)]
    return matches[offset:offset + PAGE], len(matches)


def clean_title(name):
    name = name or ""
    return " ".join(w for w in name.split() if not w.startswith(('[', '@', 'www.'))) or name or "file"


def result_keyboard(key, state, total, offset):
    def button(text, data):
        return InlineKeyboardButton(text, callback_data=data)

    def menu(label, kind):
        return button(("✅ " if kind in state['filters'] else "") + label, f"menu#{kind}#{key}")

    rows = [[button("📦 Send all", f"sendall#{key}"), menu("Language", 'language'), menu("Year", 'year')],
            [menu("Quality", 'quality'), menu("Episode", 'episode'), menu("Season", 'season')]]
    rows += [[button(f"[{get_size(f['file_size'])}] {clean_title(f['file_name'])}", f"file#{f['file_id']}")]
             for f in state['files']]
    nav = []
    if offset > 0:
        nav.append(button("⌫ Back", f"page#{max(offset - PAGE, 0)}#{key}"))
    nav.append(button(f"{offset // PAGE + 1} / {max(math.ceil(total / PAGE), 1)}", "pages"))
    if offset + PAGE < total:
        nav.append(button("Next ➪", f"page#{offset + PAGE}#{key}"))
    rows.append(nav)
    return InlineKeyboardMarkup(rows)


def option_keyboard(key, state, kind):
    values = OPTIONS[kind]
    columns = 4 if kind in ('year', 'episode') else 2
    chosen = state['filters'].get(kind)
    buttons = [InlineKeyboardButton(("✅ " if v.lower() == chosen else "") + v.title(),
                                    callback_data=f"set#{kind}#{i}#{key}") for i, v in enumerate(values)]
    rows = [buttons[i:i + columns] for i in range(0, len(buttons), columns)]
    rows.append([InlineKeyboardButton("↩️ Back to files", callback_data=f"page#0#{key}")])
    return InlineKeyboardMarkup(rows)


async def caption_and_poster(message, state, settings, seconds):
    query = state['base']
    tmdb = None
    if settings.get("tmdb"):
        try:
            tmdb = await asyncio.wait_for(get_poster(query, file=state['files'][0]['file_name']), 3)
        except Exception as e:
            logger.info("TMDB lookup skipped: %s", e)
    if tmdb:
        try:
            values = {**tmdb, 'qurey': html.escape(query), 'message': message, 'remaining_seconds': f"{seconds:.2f}"}
            caption = script.TMDB_TEMPLATE_TXT.format_map(values)
            return caption, (tmdb.get('poster') if len(caption) <= 1024 else None)
        except Exception as e:
            logger.info("TMDB template failed: %s", e)
    who = message.from_user.mention if message.from_user else "anonymous"
    return (f"<b>🔎 Results for</b> <i>{html.escape(query)}</i>\n\n"
            f"<blockquote>👤 <b>Requested by</b> ›  {who}\n⚡ <b>Found in</b> ›  {seconds:.2f}s</blockquote>\n\n"
            "<i>🗑 This message is deleted in 5 minutes</i>"), None


async def show_results(client, message, query):
    """Reply with the results. Returns False when nothing was found."""
    started = time.monotonic()
    state = {'chat': message.chat.id, 'base': query, 'filters': {},
             'owner': message.from_user.id if message.from_user else 0}
    (files, total), settings = await asyncio.gather(fetch(state), get_settings(message.chat.id))
    if not files:
        return False
    state['files'] = files
    key = f"{message.chat.id}-{message.id}"
    RESULTS[(client.me.id, key)] = state
    markup = result_keyboard(key, state, total, 0)
    caption, poster = await caption_and_poster(message, state, settings, time.monotonic() - started)
    sent = None
    if poster:
        for url in (poster, poster.replace('/w500/', '/w342/')):
            try:
                sent = await message.reply_photo(url, caption=caption, reply_markup=markup, quote=True)
                break
            except Exception as e:
                logger.info("Poster not sent: %s", e)
    if not sent:
        sent = await message.reply_text(caption, reply_markup=markup, quote=True, link_preview_options=NO_PREVIEW)
    delete_later(300, sent, message)
    return True


async def suggest_spelling(client, message, query):
    try:
        movies = await asyncio.wait_for(get_poster(query, bulk=True), 5) or []
    except Exception as e:
        logger.info("Spelling lookup failed: %s", e)
        movies = []
    titles = list(dict.fromkeys(m.get('title') for m in movies if m.get('title')))[:8]
    close = [t for t in titles if difflib.SequenceMatcher(None, query, t.lower()).ratio() >= 0.6][:3]
    for title in close:  # correct an obvious typo by itself
        if await show_results(client, message, clean_query(title)):
            return
    if titles:
        key = f"{message.chat.id}-{message.id}"
        owner = message.from_user.id if message.from_user else 0
        SPELLING[(client.me.id, key)] = (owner, titles)
        rows = [[InlineKeyboardButton(t, callback_data=f"spell#{i}#{key}")] for i, t in enumerate(titles)]
        rows.append([InlineKeyboardButton("✖️ Close", callback_data="close_data")])
        sent = await message.reply_text(script.CUDNT_FND.format(html.escape(query)),
                                        reply_markup=InlineKeyboardMarkup(rows), quote=True)
        return delete_later(600, sent)
    google = "https://www.google.com/search?q=" + re.sub(r"\s+", "+", query)
    sent = await message.reply_text(script.I_CUDNT.format(html.escape(query)), quote=True,
                                    reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔎 Google", url=google)]]))
    delete_later(30, sent)


@Client.on_message((filters.group | filters.private) & filters.text & filters.incoming & ~filters.via_bot)
async def search_text(client, message):
    text = message.text
    if is_asking(message.chat.id):
        return
    if len(text) >= 100 or text.startswith(('/', '#', ',', '!', '.')) or (message.from_user and message.from_user.is_bot):
        return
    query = clean_query(text)
    if len(query) < 2 or not any(c.isalnum() for c in query):
        return
    if not await show_results(client, message, query):
        await suggest_spelling(client, message, query)


# ---------- buttons ----------

async def edit_markup(query, markup):
    try:
        await query.edit_message_reply_markup(markup)
    except MessageNotModified:
        pass


async def not_allowed(query, owner):
    if owner and query.from_user.id != owner:
        await query.answer(script.ALRT_TXT.format(query.from_user.first_name), show_alert=True)
        return True
    return False


async def result_button(client, query, action, parts):
    key = parts[-1]
    state = RESULTS.get((client.me.id, key))
    if not state:
        return await query.answer(script.OLD_ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    if await not_allowed(query, state['owner']):
        return
    if action == 'sendall':
        settings = await bot_settings(client)
        start = 'sendfiles' if settings['url'] and settings['api'] else 'allfiles'
        return await query.answer(url=f"https://telegram.me/{client.me.username}?start={start}_{key}")
    if action == 'menu':
        await query.answer()
        return await edit_markup(query, option_keyboard(key, state, parts[1]))

    offset = 0
    if action == 'page':
        offset = int(parts[1])
        files, total = await fetch(state, offset)
    else:  # set: tapping the chosen value again removes the filter
        kind, value = parts[1], OPTIONS[parts[1]][int(parts[2])].lower()
        chosen = dict(state['filters'])
        if chosen.pop(kind, None) != value:
            chosen[kind] = value
        files, total = await fetch({**state, 'filters': chosen})
        if files:
            state['filters'] = chosen
    if not files:
        return await query.answer("🚫 No files found 🚫", show_alert=True)
    state['files'] = files
    await query.answer()
    await edit_markup(query, result_keyboard(key, state, total, offset))


async def file_button(client, query, file_id):
    replied = query.message.reply_to_message
    if replied and replied.from_user and await not_allowed(query, replied.from_user.id):
        return
    settings, file = await asyncio.gather(bot_settings(client), get_file_details(file_id))
    if not file:
        return await query.answer("No such file exists.", show_alert=True)
    start = 'short' if settings['url'] and settings['api'] else 'file'
    await query.answer(url=f"https://telegram.me/{client.me.username}?start={start}_{file_id}")


async def spelling_button(client, query, index, key):
    saved = SPELLING.get((client.me.id, key))
    message = query.message.reply_to_message
    if not saved or not message:
        return await query.answer(script.OLD_ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    owner, titles = saved
    if await not_allowed(query, owner):
        return
    await query.answer(script.TOP_ALRT_MSG)
    if await show_results(client, message, clean_query(titles[int(index)])):
        await query.message.delete()
    else:
        await query.message.edit_text(script.MVE_NT_FND)
        delete_later(10, query.message)


@Client.on_callback_query()
async def callbacks(client, query):
    parts = query.data.split('#')
    action = parts[0]
    if action in ('page', 'menu', 'set', 'sendall'):
        return await result_button(client, query, action, parts)
    if action == 'file':
        return await file_button(client, query, parts[1])
    if action == 'spell':
        return await spelling_button(client, query, parts[1], parts[2])

    await query.answer()
    if not query.message:
        return
    me = client.me
    private = query.message.chat.type == enums.ChatType.PRIVATE
    try:
        await menu_button(client, query, action, me, private)
    except MessageNotModified:
        pass
    except Exception as e:
        logger.info("Button %s failed: %s", action, e)


async def menu_button(client, query, action, me, private):
    if action == 'close_data':
        await query.message.delete()
    elif action == 'start':
        settings = await bot_settings(client)
        await query.message.edit_text(script.CLONE_START_TXT.format(query.from_user.mention, me.username, me.first_name),
                                      reply_markup=home_keyboard(client, settings, private))
    elif action in ('help', 'about'):
        other = InlineKeyboardButton('🔍 About', callback_data='about') if action == 'help' \
            else InlineKeyboardButton('🕵️ Help', callback_data='help')
        text = CLONE_HELP_TXT if action == 'help' else script.CLONE_ABOUT_TXT.format(me.mention, temp.U_NAME, temp.B_NAME)
        await query.message.edit_text(text, link_preview_options=NO_PREVIEW, reply_markup=InlineKeyboardMarkup(
            [[other, InlineKeyboardButton('🏡 Home', callback_data='start')]]))
