# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import logging, asyncio, re, ast, random, math, time, html
from urllib.parse import quote_plus
from kurigram_compat import NO_PREVIEW
import pyrogram  # saved filter buttons are eval()-ed as "pyrogram.types..."
from Script import script
from bg import Capped, delete_later, cached_keywords, forget_keywords
from plugins.connection import connection_buttons
from plugins.p_ttishow import stats_text
from info import *
from info import OWNER_ID
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, InputMediaPhoto, ChatPermissions
from pyrogram import Client, filters, enums
from pyrogram.errors import UserIsBlocked, MessageNotModified, PeerIdInvalid
from pyrogram.errors.exceptions.bad_request_400 import MediaEmpty, PhotoInvalidDimensions, WebpageMediaEmpty
from utils import get_size, is_subscribed, pub_is_subscribed, get_poster, temp, get_settings, save_group_settings, send_all
from database.users_chats_db import db
from database.ia_filterdb import delete_by_query, get_file_details, get_search_results, get_bad_files
from database.filters_mdb import del_all, find_filter, get_filters
from database.connections_mdb import active_connection, all_connections, delete_connection, if_active, make_active, make_inactive
from database.gfilters_mdb import find_gfilter, get_gfilters, del_allg

logger = logging.getLogger(__name__)
logger.setLevel(logging.ERROR)
lock = asyncio.Lock()

BUTTON = {}
CHOSEN = Capped()          # key -> buttons the user picked
SCANNED = Capped(200)      # key -> [(file, tags)]
SCAN_LIMIT = 1000
LABELS = {"lang": "Language", "quality": "Quality", "season": "Season", "episode": "Episode", "year": "Year"}
FRESH = Capped()
SPELL_CHECK = Capped()
REQUEST_LINK = {}
POSTERS = Capped(1000)
from file_tags import matches, parse, split_query
temp.GETALL, temp.SHORT = Capped(), Capped(50000)  # bounded, so memory stays flat


def per_page(settings):
    return 10 if settings.get("max_btn", True) else int(MAX_B_TN)


async def cached_poster(search, file_name):
    """TMDB is the slowest step of a search, so reuse earlier answers."""
    key = (search, re.findall(r"[1-2]\d{3}", file_name)[:1].__str__())
    if key not in POSTERS:
        result = await get_poster(search, file=file_name)
        if not result:
            return None  # do not remember failures
        POSTERS[key] = result
    return POSTERS[key]


LANGUAGE_GUIDES = ('tamil', 'english', 'hindi', 'telugu', 'malayalam', 'urdu', 'bangladesh', 'kannada', 'gujarati')
FILLER_WORDS = {"in", "upload", "series", "full", "horror", "thriller", "mystery", "print", "file"}
# Whole words only: without the closing \b, "brother" became "ther" and "newton" became "ton".
FILLER_RE = re.compile(r"\b(pl(i|e)*?(s|z+|ease|se|ese|(e+)s(e)?)|((send|snd|giv(e)?|gib)(\sme)?)|movie(s)?|new|latest|bro|bruh|broh|helo|that|find|dubbed|link|venum|iruka|pannunga|pannungga|anuppunga|anupunga|anuppungga|anupungga|film|undo|kitti|kitty|tharu|kittumo|kittum|any(one)|with\ssubtitle(s)?)\b", re.IGNORECASE)
IGNORE_RE = re.compile(r"^[/,!.\U0001F600-\U000E007F]")


def settings_keyboard(settings, grp_id):
    def row(label, key, value):
        data = f"setgs#{key}#{settings[key]}#{grp_id}"
        return [InlineKeyboardButton(label, callback_data=data), InlineKeyboardButton(value, callback_data=data)]

    def onoff(key):
        return '✔ On' if settings[key] else '✘ Oғғ'

    return InlineKeyboardMarkup([
        row('Result Page', 'button', 'Button' if settings["button"] else 'Tᴇxᴛ'),
        row('Protect Content', 'file_secure', onoff('file_secure')),
        row('TMDB', 'tmdb', onoff('tmdb')),
        row('Spell Check', 'spell_check', onoff('spell_check')),
        row('Welcome Msg', 'welcome', onoff('welcome')),
        row('Auto-Delete', 'auto_delete', '5 Mins' if settings["auto_delete"] else '✘ Oғғ'),
        row('Auto-Filter', 'auto_ffilter', onoff('auto_ffilter')),
        row('Max Buttons', 'max_btn', '10' if settings["max_btn"] else f'{MAX_B_TN}'),
        row('ShortLink', 'is_shortlink', onoff('is_shortlink')),
    ])


TOGGLES = ('button', 'file_secure', 'tmdb', 'spell_check', 'welcome', 'auto_delete', 'auto_ffilter', 'max_btn', 'is_shortlink')


async def may_manage(client, grp_id, user_id):
    """True when the user is a bot admin or an admin/owner of the group. A user who is not in the group
    (or a group the bot cannot see) is simply 'no' instead of an unhandled error."""
    if user_id in ADMINS:
        return True
    try:
        member = await client.get_chat_member(int(grp_id), user_id)
    except Exception as e:
        logger.info("Could not check %s in %s: %s", user_id, grp_id, e)
        return False
    return member.status in (enums.ChatMemberStatus.ADMINISTRATOR, enums.ChatMemberStatus.OWNER)


async def get_request_channel_link(client):
    """Invite link of REQST_CHANNEL, created once and cached."""
    if "url" not in REQUEST_LINK:
        REQUEST_LINK["url"] = (await client.create_chat_invite_link(int(REQST_CHANNEL))).invite_link
    return REQUEST_LINK["url"]

def searchable(text):
    return len(text) < 100 and not IGNORE_RE.match(text)


PUNCTUATION_RE = re.compile(r"[\[\](){}<>,!?\"`\u201c\u201d&]")


def plain_query(text):
    """The typed text, tidied the same way saved file names are (no brackets, '.', '-', '_' or '+' between words).
    'Spider-Man (2021)' -> 'spider man 2021'. Without this a query with brackets matched nothing.
    Apostrophes stay ("schindler's list") because file names keep them too."""
    text = PUNCTUATION_RE.sub(" ", text.lower().replace("\u2019", "'").replace("\u2018", "'"))
    text = re.sub(r"[_\-.+:]", " ", text)
    return " ".join(text.split())


def clean_query(text):
    """plain_query() plus the filler words people add ('please send movie ...')."""
    words = " ".join(w for w in text.lower().split() if w not in FILLER_WORDS)
    words = " ".join(FILLER_RE.sub("", words).split())
    return plain_query(words)


def clean_name(name):
    return " ".join(w for w in name.split() if not w.startswith(('[', '@', 'www.')))


def start_markup(user_id=None):
    rows = [[InlineKeyboardButton('➕ Add me to your group', url=f'http://t.me/{temp.U_NAME}?startgroup=true')]]
    perks = []
    if PREMIUM_MODE:
        perks.append(InlineKeyboardButton('💎 Premium', callback_data='buy_premium'))
    if REFERRAL_MODE:
        perks.append(InlineKeyboardButton('🎁 Refer & earn', callback_data='referral'))
    if perks:
        rows.append(perks)
    rows += [
        [InlineKeyboardButton('💰 Earn money', callback_data="shortlink_info"), InlineKeyboardButton('🎬 Movie group', url=GRP_LNK)],
        [InlineKeyboardButton('📖 Help', callback_data='help'), InlineKeyboardButton('ℹ️ About', callback_data='about')],
        [InlineKeyboardButton('📢 Updates channel', url=CHNL_LNK)],
    ]
    if CLONE_MODE:
        rows.append([InlineKeyboardButton('🤖 Create your clone bot', callback_data='clone')])
    if user_id == OWNER_ID:
        rows.append([InlineKeyboardButton('👑 Owner panel', callback_data='pnl:home')])
    return InlineKeyboardMarkup(rows)


def result_keyboard(settings, key, req, files, total, offset=0, n_offset="", back=None, pager=True):
    """The one place that draws search result buttons (used by every filter and page)."""
    pre = 'filep' if settings['file_secure'] else 'file'
    rows = [[InlineKeyboardButton("𝐒𝐞𝐧𝐝 𝐀𝐥𝐥", callback_data=f"sendfiles#{key}")]]
    chosen = CHOSEN.get(key) or {}
    menu = []
    for dim, label in LABELS.items():
        if dim == "episode" and "season" not in chosen and available(key, "season"):
            continue   # pick the season first
        if dim in chosen or available(key, dim):
            text = f"✅ {shown(dim, chosen[dim])}" if dim in chosen else label
            menu.append(InlineKeyboardButton(text, callback_data=f"m#{dim}#{key}"))
    rows += [menu[i:i + 3] for i in range(0, len(menu), 3)]
    if settings['button']:
        rows += [[InlineKeyboardButton(f"[{get_size(f['file_size'])}] {clean_name(f['file_name'])}",
                                       callback_data=f"{pre}#{f['file_id']}")] for f in files]
    if pager:
        size = per_page(settings)
        number = InlineKeyboardButton(f"{math.ceil(offset / size) + 1} / {max(1, math.ceil(total / size))}", callback_data="pages")
        nav = []
        if offset:
            nav.append(InlineKeyboardButton("⌫ 𝐁𝐀𝐂𝐊", callback_data=f"next_{req}_{key}_{max(0, offset - size)}"))
        elif n_offset:
            nav.append(InlineKeyboardButton("𝐏𝐀𝐆𝐄", callback_data="pages"))
        if offset or n_offset:
            nav.append(number)
            if n_offset:
                nav.append(InlineKeyboardButton("𝐍𝐄𝐗𝐓 ➪", callback_data=f"next_{req}_{key}_{n_offset}"))
        else:
            nav.append(InlineKeyboardButton("𝐍𝐎 𝐌𝐎𝐑𝐄 𝐏𝐀𝐆𝐄𝐒 𝐀𝐕𝐀𝐈𝐋𝐀𝐁𝐋𝐄", callback_data="pages"))
        rows.append(nav)
    if back:
        rows.append([InlineKeyboardButton("↭ ʙᴀᴄᴋ ᴛᴏ ʜᴏᴍᴇ ↭", callback_data=back)])
    return InlineKeyboardMarkup(rows)


async def build_caption(settings, files, message, user, search, started):
    """Result text. `message` is the user's search message."""
    seconds = f"{time.monotonic() - started:.2f}"
    mention = user.mention if user else "Anonymous"
    safe = html.escape(search, quote=False)
    tmdb = await cached_poster(search, files[0]['file_name']) if settings["tmdb"] else None
    cap = None
    if tmdb:
        data = dict(tmdb, qurey=safe, query=safe, search=safe, message=message, mention=mention, remaining_seconds=seconds)
        for template in (settings.get('template'), script.TMDB_TEMPLATE_TXT):
            try:
                cap = template.format(**data) + "\n\n"
                break
            except Exception as e:  # a broken custom template must not break search
                logger.warning("Bad TMDB template: %r", e)
    if cap is None:
        cap = (f"<b>🔎 Results for</b> <i>{safe}</i>\n\n"
               f"<blockquote>👤 <b>Requested by</b> ›  {mention}\n"
               f"⚡ <b>Found in</b> ›  {seconds}s\n"
               f"🤖 <b>Powered by</b> ›  {html.escape(message.chat.title or temp.B_NAME or 'Bot')}</blockquote>\n\n"
               f"<i>🗑 This message is deleted after 5 minutes</i>\n\n")
    if not settings["button"]:
        cap += "<b>🍿 Your files 👇</b>\n\n" + "".join(
            f"<b>📁 <a href='https://telegram.me/{temp.U_NAME}?start=files_{f['file_id']}'>[{get_size(f['file_size'])}] "
            f"{html.escape(clean_name(f['file_name']), quote=False)}</a></b>\n\n" for f in files)
    return cap, tmdb


@Client.on_message(filters.group & filters.text & filters.incoming)
async def give_filter(client, message):
    if message.chat.id == SUPPORT_CHAT_ID:
        _, _, total = await get_search_results(message.chat.id, message.text.lower(), max_results=1, filter=True)
        if total and message.from_user:
            await message.reply_text(f"<b>👋 Hey {message.from_user.mention}!</b>\n\n<blockquote>🔎 I found <b>{total}</b> results for <i>{html.escape(message.text)}</i>.\nThis is a support group, so files are not sent here.</blockquote>\n\n🚀 <b>Join and search here</b> ›  {GRP_LNK}")
        return
    settings = await get_settings(message.chat.id)
    if settings['fsub'] and message.from_user:
        try:
            btn = await pub_is_subscribed(client, message, settings['fsub'])
            if btn:
                btn.append([InlineKeyboardButton("Unmute Me 🔕", callback_data=f"unmuteme#{message.from_user.id}")])
                await client.restrict_chat_member(message.chat.id, message.from_user.id, ChatPermissions(can_send_messages=False))
                await message.reply_photo(photo=random.choice(PICS), caption=f"<b>👋 Hello {message.from_user.mention}!</b>\n\n<blockquote>📢 Please join the channel, then tap <b>Unmute Me</b> 😇</blockquote>", reply_markup=InlineKeyboardMarkup(btn), parse_mode=enums.ParseMode.HTML)
                return
        except Exception as e:
            logger.exception(e)
    auto = settings.get('auto_ffilter', True)
    sent = await send_filters(client, message, settings)
    if sent and settings.get('auto_delete', True):
        delete_later(300 if auto else 600, *sent)
    if auto and searchable(message.text):
        reply_msg = await message.reply_text(f"<b>🔍 Searching for</b> <i>{html.escape(message.text)}</i> <b>…</b>")
        await auto_filter(client, message.text, message, reply_msg, True, settings=settings)


@Client.on_message(filters.private & filters.text & filters.incoming)
async def pm_text(bot, message):
    content = message.text
    if not PM_SEARCH or content.startswith("#") or not searchable(content):
        return
    reply_msg = await message.reply_text(f"<b>🔍 Searching for</b> <i>{html.escape(content)}</i> <b>…</b>")
    await auto_filter(bot, content, message, reply_msg, True)


async def is_owner(query):
    """Only the person who searched may use the result buttons."""
    original = query.message.reply_to_message
    if not original or not original.from_user or original.from_user.id == query.from_user.id:
        return True
    await query.answer(f"⚠️ ʜᴇʟʟᴏ {query.from_user.first_name},\nᴛʜɪꜱ ɪꜱ ɴᴏᴛ ʏᴏᴜʀ ᴍᴏᴠɪᴇ ʀᴇQᴜᴇꜱᴛ,\nʀᴇQᴜᴇꜱᴛ ʏᴏᴜʀ'ꜱ...", show_alert=True)
    return False


async def show_results(query, key, search, settings, files, total, started, **keyboard):
    """Redraw a result message in place."""
    temp.GETALL[key] = files
    temp.SHORT[query.from_user.id] = query.message.chat.id
    markup = result_keyboard(settings, key, query.from_user.id, files, total, **keyboard)
    try:
        if settings["button"]:
            await query.edit_message_reply_markup(reply_markup=markup)
        else:
            original = query.message.reply_to_message or query.message
            asker = original.from_user if original is not query.message and original.from_user else query.from_user
            cap, _ = await build_caption(settings, files, original, asker, search, started)
            if query.message.photo:  # a poster message has a caption, not text (and the caption is capped)
                await query.message.edit_caption(cap[:1024], reply_markup=markup)
            else:
                await query.message.edit_text(cap, reply_markup=markup, link_preview_options=NO_PREVIEW)
    except MessageNotModified:
        pass


async def expired(query):
    await query.answer(script.OLD_ALRT_TXT.format(query.from_user.first_name), show_alert=True)


@Client.on_callback_query(filters.regex(r"^next_"))
async def next_page(bot, query):
    started = time.monotonic()
    _, req, key, offset = query.data.split("_")
    if int(req) not in [query.from_user.id, 0]:
        return await query.answer(script.ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    offset = int(offset) if offset.isdigit() else 0
    search = FRESH.get(key)
    if not search:
        return await expired(query)
    settings = await get_settings(query.message.chat.id)
    files, n_offset, total = await page_of(query.message.chat.id, key, search, settings, offset)
    if not files:
        return await query.answer("📭 No more files.")
    await show_results(query, key, search, settings, files, total, started, offset=offset, n_offset=n_offset)
    await query.answer()


@Client.on_callback_query(filters.regex(r"^spol#"))
async def advantage_spoll_choker(bot, query):
    _, user, movie_ = query.data.split('#')
    if int(user) != 0 and query.from_user.id != int(user):
        return await query.answer(script.ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    if movie_ == "close_spellcheck":
        return await query.message.delete()
    original = query.message.reply_to_message
    movies = SPELL_CHECK.get(f"{original.chat.id}-{original.id}") if original else None
    if not movies:
        return await expired(query)
    movie = " ".join(re.sub(r"[:\-]", " ", movies[int(movie_)]).split())
    await query.answer(script.TOP_ALRT_MSG)
    settings = await get_settings(query.message.chat.id)
    sent = await send_filters(bot, query.message, settings, text=movie)
    if sent:
        if settings.get('auto_delete', True):
            delete_later(600, *sent)
        return
    files, offset, total = await get_search_results(query.message.chat.id, movie, max_results=per_page(settings), filter=True)
    if files:
        reply_msg = await query.message.edit_text(f"<b>🔍 Searching for</b> <i>{html.escape(movie)}</i> <b>…</b>")
        await auto_filter(bot, movie, query, reply_msg, True, (movie, files, offset, total), settings=settings)
    else:
        if NO_RESULTS_MSG:
            await bot.send_message(chat_id=LOG_CHANNEL, text=script.NORSLTS.format(query.from_user.id, query.from_user.mention, movie))
        delete_later(10, await query.message.edit(script.MVE_NT_FND))


NO_FILES = "🚫 𝗡𝗼 𝗙𝗶𝗹𝗲 𝗪𝗲𝗿𝗲 𝗙𝗼𝘂𝗻𝗱 🚫"


def shown(dim, value):
    if value == "pack":
        return "📦 Complete / Combined"
    return {"season": "Season {}", "episode": "Episode {}"}.get(dim, "{}").format(value)


def available(key, dim):
    """Values of one button that still give results with the other choices."""
    others = {d: v for d, v in (CHOSEN.get(key) or {}).items() if d != dim}
    if dim == "season":
        others.pop("episode", None)
    found, pack = set(), False
    for _, tags in SCANNED.get(key) or []:
        if matches(tags, others):
            found |= tags["covers" if dim == "episode" else dim]
            pack = pack or tags["pack"]
    values = sorted(found, key=(lambda q: int(q[:-1])) if dim == "quality" else None)
    return values + ["pack"] if dim == "episode" and pack else values


async def scan(chat_id, key, search):
    """Read the tags of every matching file (up to SCAN_LIMIT)."""
    files, _, _ = await get_search_results(chat_id, search, max_results=SCAN_LIMIT, filter=True)
    SCANNED[key] = [(f, parse(f["file_name"], search)) for f in files]


async def page_of(chat_id, key, search, settings, offset=0):
    """One page of results with the chosen buttons applied: (files, next_offset, total)."""
    size, chosen = per_page(settings), CHOSEN.get(key)
    if not chosen:
        return await get_search_results(chat_id, search, offset=offset, max_results=size, filter=True)
    if key not in SCANNED:
        await scan(chat_id, key, search)
    found = [(f, t) for f, t in SCANNED[key] if matches(t, chosen)]
    if "season" in chosen:   # episodes in order
        found.sort(key=lambda x: min(x[1]["covers"], default=999))
    files = [f for f, _ in found]
    return files[offset:offset + size], (offset + size if offset + size < len(files) else ""), len(files)


@Client.on_callback_query(filters.regex(r"^m#"))
async def menu_cb_handler(client: Client, query: CallbackQuery):
    if not await is_owner(query):
        return
    _, dim, key = query.data.split("#")
    search = FRESH.get(key)
    if not search:
        return await expired(query)
    if key not in SCANNED:
        await scan(query.message.chat.id, key, search)
    buttons = [InlineKeyboardButton(shown(dim, v), callback_data=f"x#{dim}#{v}#{key}") for v in available(key, dim)]
    width = 2 if dim in ("lang", "season") else 3
    rows = [[InlineKeyboardButton(f"👇 Select {LABELS[dim]} 👇", callback_data="ident")]]
    rows += [buttons[i:i + width] for i in range(0, len(buttons), width)][:30]
    rows.append([InlineKeyboardButton("✖️ All", callback_data=f"x#{dim}#all#{key}"),
                 InlineKeyboardButton("↭ Back", callback_data=f"x#{dim}#keep#{key}")])
    try:
        await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(rows))
    except MessageNotModified:
        pass
    await query.answer()


@Client.on_callback_query(filters.regex(r"^x#"))
async def filter_cb_handler(client: Client, query: CallbackQuery):
    started = time.monotonic()
    if not await is_owner(query):
        return
    _, dim, value, key = query.data.split("#")
    search = FRESH.get(key)
    if not search:
        return await expired(query)
    chosen = dict(CHOSEN.get(key) or {})
    if value != "keep":
        chosen.pop(dim, None)
        if dim == "season":
            chosen.pop("episode", None)
        if value != "all":
            chosen[dim] = int(value) if dim in ("season", "episode") and value != "pack" else value
    CHOSEN[key] = chosen
    chat_id = query.message.chat.id
    settings = await get_settings(chat_id)
    files, n_offset, total = await page_of(chat_id, key, search, settings)
    if not files:
        return await query.answer(NO_FILES, show_alert=True)
    await show_results(query, key, search, settings, files, total, started, n_offset=n_offset)
    await query.answer()


@Client.on_callback_query()
async def cb_handler(client: Client, query: CallbackQuery):
    if query.data == "close_data":
        await query.message.delete()
    elif query.data == "get_trail":
        if not PREMIUM_MODE:
            return await query.answer()
        user_id = query.from_user.id
        if not await db.get_free_trial_status(user_id):
            await db.give_free_trail(user_id)
            return await query.message.edit_text(script.TRIAL_TXT)
        return await query.message.edit_text(script.TRIAL_USED_TXT, reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton("💎 See plans", callback_data="buy_premium")]]))

    elif query.data == "buy_premium":
        if not PREMIUM_MODE:
            return await query.answer()
        await query.answer()
        btn = [[InlineKeyboardButton("🧾 Send payment receipt", url=OWNER_LNK)],
               [InlineKeyboardButton("✖️ Close", callback_data="close_data")]]
        await query.message.reply_photo(photo=PAYMENT_QR, caption=PAYMENT_TEXT, reply_markup=InlineKeyboardMarkup(btn))
        return
    elif query.data == "gfiltersdeleteallconfirm":
        if query.from_user.id not in ADMINS:
            return await query.answer("Only bot admins can do this!", show_alert=True)
        await del_allg(query.message, 'gfilters')
        forget_keywords('gfilters')
        await query.answer("Done !")
        return
    elif query.data == "gfiltersdeleteallcancel":
        if query.from_user.id not in ADMINS:
            return await query.answer("Only bot admins can do this!", show_alert=True)
        await query.message.reply_to_message.delete()
        await query.message.delete()
        await query.answer("Process Cancelled !")
        return
    elif query.data == "delallconfirm":
        userid = query.from_user.id
        chat_type = query.message.chat.type

        if chat_type == enums.ChatType.PRIVATE:
            grpid = await active_connection(str(userid))
            if grpid is not None:
                grp_id = grpid
                try:
                    chat = await client.get_chat(grpid)
                    title = chat.title
                except:
                    await query.message.edit_text("Mᴀᴋᴇ sᴜʀᴇ I'ᴍ ᴘʀᴇsᴇɴᴛ ɪɴ ʏᴏᴜʀ ɢʀᴏᴜᴘ!!")
                    return await query.answer(MSG_ALRT)
            else:
                await query.message.edit_text(
                    "I'ᴍ ɴᴏᴛ ᴄᴏɴɴᴇᴄᴛᴇᴅ ᴛᴏ ᴀɴʏ ɢʀᴏᴜᴘs!\nCʜᴇᴄᴋ /connections ᴏʀ ᴄᴏɴɴᴇᴄᴛ ᴛᴏ ᴀɴʏ ɢʀᴏᴜᴘs"
                )
                return await query.answer(MSG_ALRT)

        elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
            grp_id = query.message.chat.id
            title = query.message.chat.title

        else:
            return await query.answer(MSG_ALRT)

        st = await client.get_chat_member(grp_id, userid)
        if (st.status == enums.ChatMemberStatus.OWNER) or (userid in ADMINS):
            await del_all(query.message, grp_id, title)
            forget_keywords(grp_id)
        else:
            await query.answer("Yᴏᴜ ɴᴇᴇᴅ ᴛᴏ ʙᴇ Gʀᴏᴜᴘ Oᴡɴᴇʀ ᴏʀ ᴀɴ Aᴜᴛʜ Usᴇʀ ᴛᴏ ᴅᴏ ᴛʜᴀᴛ!", show_alert=True)
    elif query.data == "delallcancel":
        userid = query.from_user.id
        chat_type = query.message.chat.type

        if chat_type == enums.ChatType.PRIVATE:
            await query.message.reply_to_message.delete()
            await query.message.delete()

        elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
            grp_id = query.message.chat.id
            st = await client.get_chat_member(grp_id, userid)
            if (st.status == enums.ChatMemberStatus.OWNER) or (userid in ADMINS):
                await query.message.delete()
                try:
                    await query.message.reply_to_message.delete()
                except:
                    pass
            else:
                await query.answer("Tʜᴀᴛ's ɴᴏᴛ ғᴏʀ ʏᴏᴜ!!", show_alert=True)
    elif query.data.startswith("groupcb:"):
        await query.answer()

        group_id = query.data.split(":")[1]

        act = query.data.split(":")[2]
        hr = await client.get_chat(int(group_id))
        title = hr.title
        user_id = query.from_user.id

        if act == "":
            stat = "CONNECT"
            cb = "connectcb"
        else:
            stat = "DISCONNECT"
            cb = "disconnect"

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton(f"{stat}", callback_data=f"{cb}:{group_id}"),
             InlineKeyboardButton("DELETE", callback_data=f"deletecb:{group_id}")],
            [InlineKeyboardButton("BACK", callback_data="backcb")]
        ])

        await query.message.edit_text(
            f"Gʀᴏᴜᴘ Nᴀᴍᴇ : **{title}**\nGʀᴏᴜᴘ ID : `{group_id}`",
            reply_markup=keyboard,
            parse_mode=enums.ParseMode.MARKDOWN
        )
        return
    elif query.data.startswith("connectcb:"):
        await query.answer()

        group_id = query.data.split(":")[1]

        hr = await client.get_chat(int(group_id))

        title = hr.title

        user_id = query.from_user.id

        mkact = await make_active(str(user_id), str(group_id))

        if mkact:
            await query.message.edit_text(
                f"Cᴏɴɴᴇᴄᴛᴇᴅ ᴛᴏ **{title}**",
                parse_mode=enums.ParseMode.MARKDOWN
            )
        else:
            await query.message.edit_text('Sᴏᴍᴇ ᴇʀʀᴏʀ ᴏᴄᴄᴜʀʀᴇᴅ!!', parse_mode=enums.ParseMode.MARKDOWN)
        return
    elif query.data.startswith("disconnect:"):
        await query.answer()

        group_id = query.data.split(":")[1]

        hr = await client.get_chat(int(group_id))

        title = hr.title
        user_id = query.from_user.id

        mkinact = await make_inactive(str(user_id))

        if mkinact:
            await query.message.edit_text(
                f"Dɪsᴄᴏɴɴᴇᴄᴛᴇᴅ ғʀᴏᴍ **{title}**",
                parse_mode=enums.ParseMode.MARKDOWN
            )
        else:
            await query.message.edit_text(
                f"Sᴏᴍᴇ ᴇʀʀᴏʀ ᴏᴄᴄᴜʀʀᴇᴅ!!",
                parse_mode=enums.ParseMode.MARKDOWN
            )
        return
    elif query.data.startswith("deletecb:"):
        await query.answer()

        user_id = query.from_user.id
        group_id = query.data.split(":")[1]

        delcon = await delete_connection(str(user_id), str(group_id))

        if delcon:
            await query.message.edit_text(
                "Sᴜᴄᴄᴇssғᴜʟʟʏ ᴅᴇʟᴇᴛᴇᴅ ᴄᴏɴɴᴇᴄᴛɪᴏɴ !"
            )
        else:
            await query.message.edit_text(
                f"Sᴏᴍᴇ ᴇʀʀᴏʀ ᴏᴄᴄᴜʀʀᴇᴅ!!",
                parse_mode=enums.ParseMode.MARKDOWN
            )
        return
    elif query.data == "backcb":
        await query.answer()

        userid = query.from_user.id

        groupids = await all_connections(str(userid))
        if groupids is None:
            await query.message.edit_text(
                "Tʜᴇʀᴇ ᴀʀᴇ ɴᴏ ᴀᴄᴛɪᴠᴇ ᴄᴏɴɴᴇᴄᴛɪᴏɴs!! Cᴏɴɴᴇᴄᴛ ᴛᴏ sᴏᴍᴇ ɢʀᴏᴜᴘs ғɪʀsᴛ.",
            )
            return
        buttons = await connection_buttons(client, userid, groupids)
        if buttons:
            await query.message.edit_text(
                "Yᴏᴜʀ ᴄᴏɴɴᴇᴄᴛᴇᴅ ɢʀᴏᴜᴘ ᴅᴇᴛᴀɪʟs ;\n\n",
                reply_markup=InlineKeyboardMarkup(buttons)
            )
    elif query.data.startswith("gfilteralert:"):
        grp_id = query.message.chat.id
        i = query.data.split(":")[1]
        keyword = query.data.split(":", 2)[2]
        reply_text, btn, alerts, fileid = await find_gfilter('gfilters', keyword)
        if alerts is not None:
            alerts = ast.literal_eval(alerts)
            alert = alerts[int(i)]
            alert = alert.replace("\\n", "\n").replace("\\t", "\t")
            await query.answer(alert, show_alert=True)
    
    elif query.data.startswith("alertmessage:"):
        grp_id = query.message.chat.id
        i = query.data.split(":")[1]
        keyword = query.data.split(":", 2)[2]
        reply_text, btn, alerts, fileid = await find_filter(grp_id, keyword)
        if alerts is not None:
            alerts = ast.literal_eval(alerts)
            alert = alerts[int(i)]
            alert = alert.replace("\\n", "\n").replace("\\t", "\t")
            await query.answer(alert, show_alert=True)
        
    if query.data.startswith("file"):
        original = query.message.reply_to_message
        if original and original.from_user and original.from_user.id != query.from_user.id:
            return await query.answer(f"Hᴇʏ {query.from_user.first_name}, Tʜɪs Is Nᴏᴛ Yᴏᴜʀ Mᴏᴠɪᴇ Rᴇǫᴜᴇsᴛ. Rᴇǫᴜᴇsᴛ Yᴏᴜʀ's !", show_alert=True)
        ident, file_id = query.data.split("#")
        file, settings = await asyncio.gather(get_file_details(file_id), get_settings(query.message.chat.id))
        if not file:
            return await query.answer('Nᴏ sᴜᴄʜ ғɪʟᴇ ᴇxɪsᴛ.')
        if settings['is_shortlink'] and not await db.has_premium_access(query.from_user.id):
            temp.SHORT[query.from_user.id] = query.message.chat.id
            ident = "short"
        return await query.answer(url=f"https://telegram.me/{temp.U_NAME}?start={ident}_{file_id}")

    elif query.data.startswith("sendfiles"):
        clicked = query.from_user.id
        ident, key = query.data.split("#")
        settings = await get_settings(query.message.chat.id)
        pre = 'allfilesp' if settings['file_secure'] else 'allfiles'
        try:
            if settings['is_shortlink'] and not await db.has_premium_access(query.from_user.id):
                await query.answer(url=f"https://telegram.me/{temp.U_NAME}?start=sendfiles1_{key}")
            elif settings['is_shortlink'] and await db.has_premium_access(query.from_user.id):
                await query.answer(url=f"https://telegram.me/{temp.U_NAME}?start={pre}_{key}")
                return 
            else:
                await query.answer(url=f"https://telegram.me/{temp.U_NAME}?start={pre}_{key}")
                
            
                
        except UserIsBlocked:
            await query.answer('Uɴʙʟᴏᴄᴋ ᴛʜᴇ ʙᴏᴛ ᴍᴀʜɴ !', show_alert=True)
        except PeerIdInvalid:
            await query.answer(url=f"https://telegram.me/{temp.U_NAME}?start=sendfiles3_{key}")
        except Exception as e:
            logger.exception(e)
            await query.answer(url=f"https://telegram.me/{temp.U_NAME}?start=sendfiles4_{key}")

    elif query.data.startswith("unmuteme"):
        ident, userid = query.data.split("#")
        user_id = query.from_user.id
        settings = await get_settings(int(query.message.chat.id))
        if int(userid) not in (0, user_id):
            return await query.answer("This button is not for you!", show_alert=True)
        try:
            btn = await pub_is_subscribed(client, query, settings['fsub'])
            if btn:
                await query.answer("Kindly Join Given Channel Then Click On Unmute Button", show_alert=True)
            else:
                await client.unban_chat_member(query.message.chat.id, user_id)
                await query.answer("Unmuted Successfully !", show_alert=True)
                try:
                    await query.message.delete()
                except:
                    return
        except:
            await query.answer("Not For Your My Dear", show_alert=True)
   
    elif query.data.startswith("del#"):
        file_id = query.data.split("#")[1]
        if not await get_file_details(file_id):
            return await query.answer('Nᴏ sᴜᴄʜ ғɪʟᴇ ᴇxɪsᴛ.')
        return await query.answer(url=f"https://telegram.me/{temp.U_NAME}?start=file_{file_id}")

    elif query.data.startswith("checksub"):
        if AUTH_CHANNEL and not await is_subscribed(client, query):
            await query.answer("Jᴏɪɴ ᴏᴜʀ Bᴀᴄᴋ-ᴜᴘ ᴄʜᴀɴɴᴇʟ ᴍᴀʜɴ! 😒", show_alert=True)
            return
        ident, kk, file_id = query.data.split("#")
        await query.answer(url=f"https://t.me/{temp.U_NAME}?start={kk}_{file_id}")
    
    elif query.data == "pages":
        await query.answer()
    
    elif query.data.startswith("killfilesdq"):
        if query.from_user.id not in ADMINS:
            return await query.answer("Only bot admins can do this!", show_alert=True)
        ident, keyword = query.data.split("#", 1)
        #await query.message.edit_text(f"<b>Fetching Files for your query {keyword} on DB... Please wait...</b>")
        files, total = await get_bad_files(keyword)
        await query.message.edit_text("<b>File deletion process will start in 5 seconds !</b>")
        await asyncio.sleep(5)
        deleted = 0
        async with lock:
            try:
                ids = [file["file_id"] for file in files]
                for start in range(0, len(ids), 500):
                    chunk = {'file_id': {'$in': ids[start:start + 500]}}
                    deleted += await asyncio.to_thread(delete_by_query, chunk)
            except Exception as e:
                logger.exception(e)
                await query.message.edit_text(f'Error: {e}')
            else:
                await query.message.edit_text(f"<b>Process Completed for file deletion !\n\nSuccessfully deleted {str(deleted)} files from database for your query {keyword}.</b>")
    
    elif query.data.startswith("opnsetgrp"):
        ident, grp_id = query.data.split("#")
        if not await may_manage(client, grp_id, query.from_user.id):
            return await query.answer("Yᴏᴜ Dᴏɴ'ᴛ Hᴀᴠᴇ Tʜᴇ Rɪɢʜᴛs Tᴏ Dᴏ Tʜɪs !", show_alert=True)
        title = query.message.chat.title or "this group"
        settings = await get_settings(grp_id)
        try:
            await query.message.edit_text(
                text=f"<b>Cʜᴀɴɢᴇ Yᴏᴜʀ Sᴇᴛᴛɪɴɢs Fᴏʀ {html.escape(title)} As Yᴏᴜʀ Wɪsʜ ⚙</b>",
                reply_markup=settings_keyboard(settings, grp_id),
                link_preview_options=NO_PREVIEW,
                parse_mode=enums.ParseMode.HTML
            )
        except MessageNotModified:
            pass

    elif query.data.startswith("opnsetpm"):
        ident, grp_id = query.data.split("#")
        userid = query.from_user.id
        if not await may_manage(client, grp_id, userid):
            return await query.answer("Yᴏᴜ Dᴏɴ'ᴛ Hᴀᴠᴇ Tʜᴇ Rɪɢʜᴛs Tᴏ Dᴏ Tʜɪs !", show_alert=True)
        title = query.message.chat.title or "this group"
        settings = await get_settings(grp_id)
        try:  # send the menu first: if the admin never started the bot, say so instead of claiming it was sent
            await client.send_message(
                chat_id=userid,
                text=f"<b>Cʜᴀɴɢᴇ Yᴏᴜʀ Sᴇᴛᴛɪɴɢs Fᴏʀ {html.escape(title)} As Yᴏᴜʀ Wɪsʜ ⚙</b>",
                reply_markup=settings_keyboard(settings, grp_id),
                link_preview_options=NO_PREVIEW,
                parse_mode=enums.ParseMode.HTML
            )
        except (PeerIdInvalid, UserIsBlocked):
            return await query.answer(f"Start the bot in PM first (t.me/{temp.U_NAME}), then press this button again.", show_alert=True)
        try:
            await query.message.edit_text(
                f"<b>Yᴏᴜʀ sᴇᴛᴛɪɴɢs ᴍᴇɴᴜ ғᴏʀ {html.escape(title)} ʜᴀs ʙᴇᴇɴ sᴇɴᴛ ᴛᴏ ʏᴏᴜʀ PM</b>",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Check PM", url=f"telegram.me/{temp.U_NAME}")]]))
        except MessageNotModified:
            pass

    elif query.data.startswith("show_option"):
        ident, from_user = query.data.split("#")
        btn = [[
                InlineKeyboardButton("Unavailable", callback_data=f"unavailable#{from_user}"),
                InlineKeyboardButton("Uploaded", callback_data=f"uploaded#{from_user}")
             ],[
                InlineKeyboardButton("Already Available", callback_data=f"already_available#{from_user}")
              ]]
        btn2 = [[
                 InlineKeyboardButton("View Status", url=f"{query.message.link}")
               ]]
        if query.from_user.id in ADMINS:
            user = await client.get_users(from_user)
            reply_markup = InlineKeyboardMarkup(btn)
            await query.message.edit_reply_markup(reply_markup)
            await query.answer("Hᴇʀᴇ ᴀʀᴇ ᴛʜᴇ ᴏᴘᴛɪᴏɴs !")
        else:
            await query.answer("Yᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ sᴜғғɪᴄɪᴀɴᴛ ʀɪɢʜᴛs ᴛᴏ ᴅᴏ ᴛʜɪs !", show_alert=True)
        
    elif query.data.startswith("unavailable"):
        ident, from_user = query.data.split("#")
        btn = [[
                InlineKeyboardButton("⚠️ Unavailable ⚠️", callback_data=f"unalert#{from_user}")
              ]]
        btn2 = [[
                 InlineKeyboardButton('Join Channel', url=await get_request_channel_link(client)),
                 InlineKeyboardButton("View Status", url=f"{query.message.link}")
               ]]
        if query.from_user.id in ADMINS:
            user = await client.get_users(from_user)
            reply_markup = InlineKeyboardMarkup(btn)
            content = html.escape(query.message.text)
            await query.message.edit_text(f"<b><strike>{content}</strike></b>")
            await query.message.edit_reply_markup(reply_markup)
            await query.answer("Sᴇᴛ ᴛᴏ Uɴᴀᴠᴀɪʟᴀʙʟᴇ !")
            try:
                await client.send_message(chat_id=int(from_user), text=f"<b>Hᴇʏ {user.mention}, Sᴏʀʀʏ Yᴏᴜʀ ʀᴇᴏ̨ᴜᴇsᴛ ɪs ᴜɴᴀᴠᴀɪʟᴀʙʟᴇ. Sᴏ ᴏᴜʀ ᴍᴏᴅᴇʀᴀᴛᴏʀs ᴄᴀɴ'ᴛ ᴜᴘʟᴏᴀᴅ ɪᴛ.</b>", reply_markup=InlineKeyboardMarkup(btn2))
            except UserIsBlocked:
                await client.send_message(chat_id=int(SUPPORT_CHAT_ID), text=f"<b>Hᴇʏ {user.mention}, Sᴏʀʀʏ Yᴏᴜʀ ʀᴇᴏ̨ᴜᴇsᴛ ɪs ᴜɴᴀᴠᴀɪʟᴀʙʟᴇ. Sᴏ ᴏᴜʀ ᴍᴏᴅᴇʀᴀᴛᴏʀs ᴄᴀɴ'ᴛ ᴜᴘʟᴏᴀᴅ ɪᴛ.\n\nNᴏᴛᴇ: Tʜɪs ᴍᴇssᴀɢᴇ ɪs sᴇɴᴛ ᴛᴏ ᴛʜɪs ɢʀᴏᴜᴘ ʙᴇᴄᴀᴜsᴇ ʏᴏᴜ'ᴠᴇ ʙʟᴏᴄᴋᴇᴅ ᴛʜᴇ ʙᴏᴛ. Tᴏ sᴇɴᴅ ᴛʜɪs ᴍᴇssᴀɢᴇ ᴛᴏ ʏᴏᴜʀ PM, Mᴜsᴛ ᴜɴʙʟᴏᴄᴋ ᴛʜᴇ ʙᴏᴛ.</b>", reply_markup=InlineKeyboardMarkup(btn2))
        else:
            await query.answer("Yᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ sᴜғғɪᴄɪᴀɴᴛ ʀɪɢʜᴛs ᴛᴏ ᴅᴏ ᴛʜɪs !", show_alert=True)

    elif query.data.startswith("uploaded"):
        ident, from_user = query.data.split("#")
        btn = [[
                InlineKeyboardButton("✅ Uploaded ✅", callback_data=f"upalert#{from_user}")
              ]]
        btn2 = [[
                 InlineKeyboardButton('Join Channel', url=await get_request_channel_link(client)),
                 InlineKeyboardButton("View Status", url=f"{query.message.link}")
               ],[
                 InlineKeyboardButton("Reǫuest Group Link", url=GRP_LNK)
               ]]
        if query.from_user.id in ADMINS:
            user = await client.get_users(from_user)
            reply_markup = InlineKeyboardMarkup(btn)
            content = html.escape(query.message.text)
            await query.message.edit_text(f"<b><strike>{content}</strike></b>")
            await query.message.edit_reply_markup(reply_markup)
            await query.answer("Sᴇᴛ ᴛᴏ Uᴘʟᴏᴀᴅᴇᴅ !")
            try:
                await client.send_message(chat_id=int(from_user), text=f"<b>Hᴇʏ {user.mention}, Yᴏᴜʀ ʀᴇᴏ̨ᴜᴇsᴛ ʜᴀs ʙᴇᴇɴ ᴜᴘʟᴏᴀᴅᴇᴅ ʙʏ ᴏᴜʀ ᴍᴏᴅᴇʀᴀᴛᴏʀs. Kɪɴᴅʟʏ sᴇᴀʀᴄʜ ɪɴ ᴏᴜʀ Gʀᴏᴜᴘ.</b>", reply_markup=InlineKeyboardMarkup(btn2))
            except UserIsBlocked:
                await client.send_message(chat_id=int(SUPPORT_CHAT_ID), text=f"<b>Hᴇʏ {user.mention}, Yᴏᴜʀ ʀᴇᴏ̨ᴜᴇsᴛ ʜᴀs ʙᴇᴇɴ ᴜᴘʟᴏᴀᴅᴇᴅ ʙʏ ᴏᴜʀ ᴍᴏᴅᴇʀᴀᴛᴏʀs. Kɪɴᴅʟʏ sᴇᴀʀᴄʜ ɪɴ ᴏᴜʀ Gʀᴏᴜᴘ.\n\nNᴏᴛᴇ: Tʜɪs ᴍᴇssᴀɢᴇ ɪs sᴇɴᴛ ᴛᴏ ᴛʜɪs ɢʀᴏᴜᴘ ʙᴇᴄᴀᴜsᴇ ʏᴏᴜ'ᴠᴇ ʙʟᴏᴄᴋᴇᴅ ᴛʜᴇ ʙᴏᴛ. Tᴏ sᴇɴᴅ ᴛʜɪs ᴍᴇssᴀɢᴇ ᴛᴏ ʏᴏᴜʀ PM, Mᴜsᴛ ᴜɴʙʟᴏᴄᴋ ᴛʜᴇ ʙᴏᴛ.</b>", reply_markup=InlineKeyboardMarkup(btn2))
        else:
            await query.answer("Yᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ sᴜғғɪᴄɪᴀɴᴛ ʀɪɢᴛs ᴛᴏ ᴅᴏ ᴛʜɪs !", show_alert=True)

    elif query.data.startswith("already_available"):
        ident, from_user = query.data.split("#")
        btn = [[
            InlineKeyboardButton("🟢 Already Available 🟢", callback_data=f"alalert#{from_user}")
        ]]
        btn2 = [[
            InlineKeyboardButton('Join Channel', url=await get_request_channel_link(client)),
            InlineKeyboardButton("View Status", url=f"{query.message.link}")
        ],[
            InlineKeyboardButton("Reǫuest Group Link", url=GRP_LNK)
        ]]
        if query.from_user.id in ADMINS:
            user = await client.get_users(from_user)
            reply_markup = InlineKeyboardMarkup(btn)
            content = html.escape(query.message.text)
            await query.message.edit_text(f"<b><strike>{content}</strike></b>")
            await query.message.edit_reply_markup(reply_markup)
            await query.answer("Sᴇᴛ ᴛᴏ Aʟʀᴇᴀᴅʏ Aᴠᴀɪʟᴀʙʟᴇ !")
            try:
                await client.send_message(chat_id=int(from_user), text=f"<b>Hᴇʏ {user.mention}, Yᴏᴜʀ ʀᴇᴏ̨ᴜᴇsᴛ ɪs ᴀʟʀᴇᴀᴅʏ ᴀᴠᴀɪʟᴀʙʟᴇ ᴏɴ ᴏᴜʀ ʙᴏᴛ's ᴅᴀᴛᴀʙᴀsᴇ. Kɪɴᴅʟʏ sᴇᴀʀᴄʜ ɪɴ ᴏᴜʀ Gʀᴏᴜᴘ.</b>", reply_markup=InlineKeyboardMarkup(btn2))
            except UserIsBlocked:
                await client.send_message(chat_id=int(SUPPORT_CHAT_ID), text=f"<b>Hᴇʏ {user.mention}, Yᴏᴜʀ ʀᴇᴏ̨ᴜᴇsᴛ ɪs ᴀʟʀᴇᴀᴅʏ ᴀᴠᴀɪʟᴀʙʟᴇ ᴏɴ ᴏᴜʀ ʙᴏᴛ's ᴅᴀᴛᴀʙᴀsᴇ. Kɪɴᴅʟʏ sᴇᴀʀᴄʜ ɪɴ ᴏᴜʀ Gʀᴏᴜᴘ.\n\nNᴏᴛᴇ: Tʜɪs ᴍᴇssᴀɢᴇ ɪs sᴇɴᴛ ᴛᴏ ᴛʜɪs ɢʀᴏᴜᴘ ʙᴇᴄᴀᴜsᴇ ʏᴏᴜ'ᴠᴇ ʙʟᴏᴄᴋᴇᴅ ᴛʜᴇ ʙᴏᴛ. Tᴏ sᴇɴᴅ ᴛʜɪs ᴍᴇssᴀɢᴇ ᴛᴏ ʏᴏᴜʀ PM, Mᴜsᴛ ᴜɴʙʟᴏᴄᴋ ᴛʜᴇ ʙᴏᴛ.</b>", reply_markup=InlineKeyboardMarkup(btn2))
        else:
            await query.answer("Yᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ sᴜғғɪᴄɪᴀɴᴛ ʀɪɢᴛs ᴛᴏ ᴅᴏ ᴛʜɪs !", show_alert=True)

    elif query.data.startswith("alalert"):
        ident, from_user = query.data.split("#")
        if int(query.from_user.id) == int(from_user):
            user = await client.get_users(from_user)
            await query.answer(f"Hᴇʏ {user.first_name}, Yᴏᴜʀ Rᴇᴏ̨ᴜᴇsᴛ ɪs Aʟʀᴇᴀᴅʏ Aᴠᴀɪʟᴀʙʟᴇ !", show_alert=True)
        else:
            await query.answer("Yᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ sᴜғғɪᴄɪᴀɴᴛ ʀɪɢᴛs ᴛᴏ ᴅᴏ ᴛʜɪs !", show_alert=True)

    elif query.data.startswith("upalert"):
        ident, from_user = query.data.split("#")
        if int(query.from_user.id) == int(from_user):
            user = await client.get_users(from_user)
            await query.answer(f"Hᴇʏ {user.first_name}, Yᴏᴜʀ Rᴇᴏ̨ᴜᴇsᴛ ɪs Uᴘʟᴏᴀᴅᴇᴅ !", show_alert=True)
        else:
            await query.answer("Yᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ sᴜғғɪᴄɪᴀɴᴛ ʀɪɢᴛs ᴛᴏ ᴅᴏ ᴛʜɪs !", show_alert=True)
        
    elif query.data.startswith("unalert"):
        ident, from_user = query.data.split("#")
        if int(query.from_user.id) == int(from_user):
            user = await client.get_users(from_user)
            await query.answer(f"Hᴇʏ {user.first_name}, Yᴏᴜʀ Rᴇᴏ̨ᴜᴇsᴛ ɪs Uɴᴀᴠᴀɪʟᴀʙʟᴇ !", show_alert=True)
        else:
            await query.answer("Yᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ sᴜғғɪᴄɪᴀɴᴛ ʀɪɢᴛs ᴛᴏ ᴅᴏ ᴛʜɪs !", show_alert=True)

    elif query.data == "reqinfo":
        await query.answer(text=script.REQINFO, show_alert=True)

    elif query.data == "select":
        await query.answer(text=script.SELECT, show_alert=True)

    elif query.data == "sinfo":
        await query.answer(text=script.SINFO, show_alert=True)

    elif query.data == "start":
        reply_markup = start_markup(query.from_user.id)
        await query.message.edit_media(
            InputMediaPhoto(random.choice(PICS), caption=script.START_TXT.format(query.from_user.mention, temp.U_NAME, temp.B_NAME), parse_mode=enums.ParseMode.HTML),
            reply_markup=reply_markup
        )
        await query.answer(MSG_ALRT)

    elif query.data == "clone":
        buttons = [[
            InlineKeyboardButton('⟸ Back', callback_data='start')
        ]]
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_media(
            InputMediaPhoto(random.choice(PICS), caption=script.CLONE_TXT, parse_mode=enums.ParseMode.HTML),
            reply_markup=reply_markup
        )
        
    elif query.data == "about":
        buttons = [[
            InlineKeyboardButton('Support Group', url=GRP_LNK),
            InlineKeyboardButton('Source Code', url="https://github.com/VJBots/VJ-FILTER-BOT")
        ],[
            InlineKeyboardButton('Home', callback_data='start'),
            InlineKeyboardButton('Close', callback_data='close_data')
        ]]
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_media(
            InputMediaPhoto(random.choice(PICS), caption=script.ABOUT_TXT.format(temp.U_NAME, temp.B_NAME, OWNER_LNK), parse_mode=enums.ParseMode.HTML),
            reply_markup=reply_markup
        )
    elif query.data == "referral":
        if not REFERRAL_MODE:
            return await query.answer()
        await query.answer()
        from plugins.commands import referral_page  # imported here: commands.py imports this module
        text, rows = await referral_page(query.from_user.id)
        rows.append([InlineKeyboardButton("✖️ Close", callback_data="close_data")])
        await query.message.reply_text(text, reply_markup=InlineKeyboardMarkup(rows), link_preview_options=NO_PREVIEW)
    elif query.data in ("stats", "rfrsh"):
        await query.answer("Fetching MongoDb DataBase")
        reply_markup = InlineKeyboardMarkup([[
            InlineKeyboardButton('⟸ Back', callback_data='help'),
            InlineKeyboardButton('⟲ Refresh', callback_data='rfrsh')
        ]])
        text = await stats_text()
        await query.message.edit_media(
            InputMediaPhoto(random.choice(PICS), caption=text, parse_mode=enums.ParseMode.HTML),
            reply_markup=reply_markup
        )
    elif query.data == "shortlink_info":
        btn = [[
            InlineKeyboardButton("👇Select Your Language 👇", callback_data="laninfo")
        ],[
            InlineKeyboardButton("Tamil", callback_data="tamil_info"),
            InlineKeyboardButton("English", callback_data="english_info"),
            InlineKeyboardButton("Hindi", callback_data="hindi_info")
        ],[
            InlineKeyboardButton("Malayalam", callback_data="malayalam_info"),
            InlineKeyboardButton("Urdu", callback_data="urdu_info"),
            InlineKeyboardButton("Bangla", callback_data="bangladesh_info")
        ],[
            InlineKeyboardButton("Telugu", callback_data="telugu_info"),
            InlineKeyboardButton("Kannada", callback_data="kannada_info"),
            InlineKeyboardButton("Gujarati", callback_data="gujarati_info")
        ],[
            InlineKeyboardButton("⟸ Back", callback_data="start")
        ]]
        reply_markup = InlineKeyboardMarkup(btn)
        await query.message.edit_media(
            InputMediaPhoto(random.choice(PICS), caption=(script.SHORTLINK_INFO), parse_mode=enums.ParseMode.HTML),
            reply_markup=reply_markup
        )
    elif query.data.endswith("_info") and query.data[:-5] in LANGUAGE_GUIDES:
        text = getattr(script, query.data[:-5].upper() + "_INFO")
        text = text.replace("{message.from_user.mention}", query.from_user.mention)
        markup = InlineKeyboardMarkup([[
            InlineKeyboardButton("⟸ Back", callback_data="start"),
            InlineKeyboardButton("Contact", url=OWNER_LNK)
        ]])
        if query.message.photo and len(text) <= 1024:
            await query.message.edit_caption(text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
        elif query.message.photo:  # too long for a caption: send it as a new message in place of the photo
            await query.message.reply_text(text, reply_markup=markup, parse_mode=enums.ParseMode.HTML, link_preview_options=NO_PREVIEW)
            await query.message.delete()
        else:
            await query.message.edit_text(text, reply_markup=markup, parse_mode=enums.ParseMode.HTML, link_preview_options=NO_PREVIEW)
    elif query.data.startswith("setgs"):
        ident, set_type, status, grp_id = query.data.split("#")
        grpid = int(grp_id)
        if set_type not in TOGGLES:
            return await query.answer()
        if not await may_manage(client, grpid, query.from_user.id):
            return await query.answer("Yᴏᴜ Dᴏɴ'ᴛ Hᴀᴠᴇ Tʜᴇ Rɪɢʜᴛs Tᴏ Dᴏ Tʜɪs !", show_alert=True)

        # Flip the value that is saved NOW, not the one printed on the button: a second admin (or an old
        # menu) could be looking at a stale value and the toggle would then set it the wrong way.
        settings = await get_settings(grpid)
        new_value = not settings[set_type]
        if set_type == "is_shortlink" and new_value and not settings.get('shortlink'):
            return await query.answer(text="First Add Your Shortlink Url And Api By /shortlink Command, Then Turn Me On.", show_alert=True)
        await save_group_settings(grpid, set_type, new_value)
        settings[set_type] = new_value

        try:
            await query.message.edit_reply_markup(settings_keyboard(settings, grp_id))
        except MessageNotModified:
            pass
        return await query.answer("Sᴀᴠᴇᴅ ✔")
    try:
        await query.answer(MSG_ALRT)
    except Exception:
        pass  # this query was already answered above

async def auto_filter(client, name, msg, reply_msg, ai_search, spoll=False, settings=None):
    started = time.monotonic()
    if not spoll:
        message = msg
        if not searchable(message.text):
            return await reply_msg.delete()
        settings = settings or await get_settings(message.chat.id)
        files, offset, total, wanted = [], "", 0, {}
        # Filler words are also real title words ("New York", "Find Me", "Horror Story"), so when the
        # cleaned query finds nothing the plain text is tried before giving up.
        tried = []
        for search in (clean_query(name), plain_query(name)):
            if not search or search in tried:
                continue
            tried.append(search)
            search, wanted = split_query(search)
            files, offset, total = await get_search_results(message.chat.id, search, max_results=per_page(settings), filter=True)
            if files:
                break
        if not files:
            if settings["spell_check"]:
                return await advantage_spell_chok(client, name, msg, reply_msg, ai_search)
            # the bot sends HTML: markdown stars were shown as text, and an unescaped < in a query broke the message
            notice = await reply_msg.edit_text(f"<b>😕 No files found for</b> <i>{html.escape(name)}</i>\n\n<blockquote>✅ Check the spelling and try again</blockquote>")
            if settings.get('auto_delete', True):
                delete_later(60, notice)
            return notice
    else:
        message = msg.message.reply_to_message  # msg is the callback query
        search, files, offset, total = spoll
        wanted = {}
        settings = settings or await get_settings(message.chat.id)
    key = f"{message.chat.id}-{message.id}"
    req = message.from_user.id if message.from_user else 0
    FRESH[key] = search
    CHOSEN[key] = {}
    SCANNED.pop(key, None)
    await scan(message.chat.id, key, search)
    if wanted and any(matches(t, wanted) for _, t in SCANNED[key]):
        CHOSEN[key] = wanted
        files, offset, total = await page_of(message.chat.id, key, search, settings)
    temp.GETALL[key] = files
    temp.SHORT[req] = message.chat.id
    markup = result_keyboard(settings, key, req, files, total, n_offset=offset)
    cap, tmdb = await build_caption(settings, files, message, message.from_user, search, started)

    result = None
    poster = tmdb.get('poster') if tmdb else None
    if poster and settings["button"] and len(cap) <= 1024:  # a photo caption holds 1024 characters at most
        for url in (poster, poster.replace('/w500/', '/w342/')):
            try:
                result = await message.reply_photo(photo=url, caption=cap, reply_markup=markup)
                break
            except (MediaEmpty, PhotoInvalidDimensions, WebpageMediaEmpty):
                continue
            except Exception as e:  # e.g. caption too long for a photo: fall back to text
                logger.warning(e)
                break
        if result:
            await reply_msg.delete()
    if not result:
        result = await reply_msg.edit_text(text=cap, reply_markup=markup, link_preview_options=NO_PREVIEW)
    if settings.get('auto_delete', True):
        delete_later(300, result, message)


async def advantage_spell_chok(client, name, msg, reply_msg, vj_search):
    mv_id = f"{msg.chat.id}-{msg.id}"
    mv_rqst = name
    reqstr = msg.from_user
    reqstr1 = reqstr.id if reqstr else 0
    settings = await get_settings(msg.chat.id)
    async def no_result():
        if NO_RESULTS_MSG and reqstr:
            await client.send_message(chat_id=LOG_CHANNEL, text=script.NORSLTS.format(reqstr.id, reqstr.mention, mv_rqst))
        button = [[InlineKeyboardButton("Google", url="https://www.google.com/search?q=" + quote_plus(mv_rqst))]]
        delete_later(30, await reply_msg.edit_text(text=script.I_CUDNT.format(html.escape(mv_rqst)), reply_markup=InlineKeyboardMarkup(button)))

    try:
        movies = await get_poster(mv_rqst, bulk=True)
    except Exception as e:
        logger.exception(e)
        movies = None
    movies = [m for m in (movies or []) if m.get('title')]
    if not movies:
        return await no_result()
    movielist = []
    for movie in movies:  # "Title" and "Title 2021" (year skipped when TMDB has none); no repeats
        title = movie['title'].strip()
        year = movie.get('year')
        for entry in (title, f"{title} {year}" if year and year != "N/A" else None):
            if entry and entry not in movielist:
                movielist.append(entry)
    movielist = movielist[:20]
    SPELL_CHECK[mv_id] = movielist
    if AI_SPELL_CHECK == True and vj_search == True:
        await reply_msg.edit_text("<b><i>I Am Trying To Find Your Movie With Your Wrong Spelling.</i></b>")
        first = mv_rqst[:1].lower()
        titles = list(dict.fromkeys(m['title'] for m in movies if m['title'][:1].lower() == first))
        found = await asyncio.gather(*(get_search_results(msg.chat.id, t.lower(), max_results=1, filter=True) for t in titles))
        for title, (files, _, _) in zip(titles, found):
            if files:
                return await auto_filter(client, title, msg, reply_msg, False, settings=settings)
        return await no_result()
    else:
        btn = [
            [
                InlineKeyboardButton(
                    text=movie_name.strip(),
                    callback_data=f"spol#{reqstr1}#{k}",
                )
            ]
            for k, movie_name in enumerate(movielist)
        ]
        btn.append([InlineKeyboardButton(text="Close", callback_data=f'spol#{reqstr1}#close_spellcheck')])
        spell_check_del = await reply_msg.edit_text(
            text=script.CUDNT_FND.format(html.escape(mv_rqst)),
            reply_markup=InlineKeyboardMarkup(btn)
        )
        if settings.get('auto_delete', True):
            delete_later(600, spell_check_del)

def _matching_keyword(keywords, text):
    for keyword in sorted(keywords, key=len, reverse=True):
        if re.search(r"(?<!\w)" + re.escape(keyword) + r"(?!\w)", text, flags=re.IGNORECASE):
            return keyword


async def _send_filter(client, message, found, protect):
    """Send one saved filter reply. Returns the sent message or None."""
    reply_text, btn, _, fileid = found
    if btn is None:
        return None
    reply_text = (reply_text or "").replace("\\n", "\n").replace("\\t", "\t")
    reply_id = message.reply_to_message.id if message.reply_to_message else message.id
    try:
        markup = None if btn == "[]" else InlineKeyboardMarkup(eval(btn))
        if fileid == "None":
            return await client.send_message(
                message.chat.id, reply_text, link_preview_options=NO_PREVIEW,
                reply_markup=markup, protect_content=protect, reply_to_message_id=reply_id)
        return await client.send_cached_media(
            message.chat.id, fileid, caption=reply_text, reply_markup=markup,
            protect_content=protect, reply_to_message_id=reply_id)
    except Exception as e:
        logger.exception(e)


async def send_filters(client, message, settings, text=None):
    """Send the matching global and group filters. Returns the messages sent."""
    name = text or message.text
    group_id = message.chat.id
    global_words, group_words = await asyncio.gather(
        cached_keywords('gfilters', lambda: get_gfilters('gfilters')),
        cached_keywords(group_id, lambda: get_filters(group_id)))
    sent = []
    keyword = _matching_keyword(global_words, name)
    if keyword:
        sent.append(await _send_filter(client, message, await find_gfilter('gfilters', keyword), False))
    keyword = _matching_keyword(group_words, name)
    if keyword:
        sent.append(await _send_filter(client, message, await find_filter(group_id, keyword), bool(settings.get("file_secure"))))
    return [m for m in sent if m]
