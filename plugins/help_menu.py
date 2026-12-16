"""The /help command and the paged "all features" menu."""

import random

from kurigram_compat import NO_PREVIEW
from pyrogram import Client, filters, enums
from pyrogram.errors import MessageNotModified
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery

from info import ADMINS, START_PICTURES, PREMIUM_MODE, REFERRAL_MODE
from menu_data import FEATURES, HOME_TEXT, PER_PAGE

# callback_data used by buttons on messages sent before this menu existed
OLD_BUTTONS = {
    "manuelfilter": "manual", "button": "buttons", "autofilter": "auto", "coct": "connect",
    "store_file": "store", "r_txt": "rename", "s_txt": "stream", "tele": "telegraph",
    "share": "share", "json": "json", "sticker": "sticker",
}
OLD_MENUS = ("help", "filters", "global_filters", "admin", "extra")


def _visible(user_id):
    return [f for f in FEATURES if not f["admin"] or user_id in ADMINS]


def _button(text, data):
    return InlineKeyboardButton(text, callback_data=data)


def menu_page(user_id, page=0):
    """(text, keyboard) for one page of feature buttons."""
    features = _visible(user_id)
    pages = (len(features) + PER_PAGE - 1) // PER_PAGE
    page %= pages
    shown = features[page * PER_PAGE:(page + 1) * PER_PAGE]

    text = HOME_TEXT + "\n" + "\n".join(f"▸ <b>{f['label']}</b>  ›  <i>{f['summary']}</i>" for f in shown)
    buttons = [_button(f["label"], f"hm:f:{f['id']}") for f in shown]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    rows.append([
        _button("⟸ Back", f"hm:p:{(page - 1) % pages}"),
        _button(f"{page + 1}/{pages}", "hm:noop"),
        _button("Next ⟹", f"hm:p:{(page + 1) % pages}"),
    ])
    rows.append([_button("🏠 Home", "start"), _button("✖️ Close", "close_data")])
    return text, InlineKeyboardMarkup(rows)


def feature_page(user_id, key):
    """(text, keyboard) for one feature, or None if this user may not see it."""
    features = _visible(user_id)
    index = next((i for i, f in enumerate(features) if f["id"] == key), None)
    if index is None:
        return None
    feature = features[index]
    previous = features[index - 1]
    following = features[(index + 1) % len(features)]

    rows = []
    if key == "earn":
        rows.append([_button("🌐 Guide in your language", "shortlink_info")])
    # these two buttons do nothing while their mode is switched off, so they are only shown when it is on
    if key == "premium" and PREMIUM_MODE:
        rows.append([_button("💎 See plans", "buy_premium")])
    if key == "referral" and REFERRAL_MODE:
        rows.append([_button("🎁 My invite link", "referral")])
    rows.append([_button("⟸ Back", f"hm:f:{previous['id']}"), _button("Next ⟹", f"hm:f:{following['id']}")])
    rows.append([_button("☰ All features", f"hm:p:{index // PER_PAGE}"), _button("🏠 Home", "start")])
    return f"<b>{feature['label']}</b>\n<i>{feature['summary']}</i>\n\n{feature['text']}", InlineKeyboardMarkup(rows)


@Client.on_message(filters.command(["help", "features"]) & filters.incoming)
async def help_command(client, message):
    user_id = message.from_user.id if message.from_user else None
    # admin pages are only listed in private chat
    if message.chat.type != enums.ChatType.PRIVATE:
        user_id = None
    text, markup = menu_page(user_id)
    await message.reply_photo(photo=random.choice(START_PICTURES), caption=text, reply_markup=markup,
                              parse_mode=enums.ParseMode.HTML)


_PATTERN = r"^(hm:.*|" + "|".join(list(OLD_BUTTONS) + list(OLD_MENUS)) + r")$"


@Client.on_callback_query(filters.regex(_PATTERN))
async def help_buttons(client, query: CallbackQuery):
    data, user_id = query.data, query.from_user.id
    if data == "hm:noop":
        return await query.answer()

    if data.startswith("hm:p:"):
        result = menu_page(user_id, int(data[5:]))
    elif data.startswith("hm:f:") or data in OLD_BUTTONS:
        result = feature_page(user_id, OLD_BUTTONS.get(data) or data[5:])
    else:
        result = menu_page(user_id)
    if result is None:
        return await query.answer("This page is only for the bot's admins.", show_alert=True)

    text, markup = result
    try:
        if query.message.photo:  # /help and /start are photos: change the caption
            await query.message.edit_caption(text, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
        else:
            await query.message.edit_text(text, reply_markup=markup, parse_mode=enums.ParseMode.HTML,
                                          link_preview_options=NO_PREVIEW)
    except MessageNotModified:
        pass
    await query.answer()
