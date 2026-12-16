"""Everything this bot needs on top of Kurigram. Import it before building any keyboard.

1. BotClient      - Client with ask() / listen() / stop_listening()
2. Buttons        - every inline button is sent in small caps and with a colour
3. NO_PREVIEW     - pass as link_preview_options= to hide web page previews
"""

import asyncio
import copy
import unicodedata

from pyrogram import Client, StopPropagation, enums, filters, types
from pyrogram.handlers import MessageHandler

NO_PREVIEW = types.LinkPreviewOptions(is_disabled=True)


# ---------------------------------------------------------------- ask / listen
class ListenerTimeout(asyncio.TimeoutError):
    pass


class ListenerStopped(StopPropagation):
    """A newer question replaced this one, or stop_listening() was called."""


async def _is_answer(_, client, message):  # honours the filters given to ask()/listen()
    return not message.outgoing and not message.service and await client._find_match(message)


async def _deliver(client, message):
    found = client._find_listener(message)
    if found:
        found[1].set_result(message)
        message.stop_propagation()  # the answer must not reach other handlers
    message.continue_propagation()


class BotClient(Client):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._listeners = {}  # (chat_id, user_id) -> (filters, future)
        # Must be added before start(): adding a handler while another one is waiting would deadlock.
        self.add_handler(MessageHandler(_deliver, filters.create(_is_answer)), group=-100)

    def _find_listener(self, message):
        if not message.chat:
            return None
        user_id = message.from_user.id if message.from_user else None
        for key in ((message.chat.id, user_id), (message.chat.id, None)):
            entry = self._listeners.get(key)
            if entry and not entry[1].done():
                return entry
        return None

    async def _find_match(self, message):
        entry = self._find_listener(message)
        return entry is not None and (entry[0] is None or await entry[0](self, message))

    def stop_listening(self, chat_id, user_id=None):
        entry = self._listeners.pop((chat_id, user_id), None)
        if entry and not entry[1].done():
            entry[1].set_exception(ListenerStopped())

    def _register(self, chat_id, user_id, flt):
        self.stop_listening(chat_id, user_id)
        future = asyncio.get_running_loop().create_future()
        self._listeners[(chat_id, user_id)] = (flt, future)
        return future

    async def _wait(self, key, future, timeout):
        try:
            return await asyncio.wait_for(future, timeout)
        except asyncio.TimeoutError:
            raise ListenerTimeout from None
        finally:
            if self._listeners.get(key, (None, None))[1] is future:
                del self._listeners[key]

    async def listen(self, chat_id, filters=None, timeout=None, user_id=None):
        future = self._register(chat_id, user_id, filters)
        return await self._wait((chat_id, user_id), future, timeout)

    async def ask(self, chat_id, text, filters=None, timeout=None, user_id=None, **kwargs):
        future = self._register(chat_id, user_id, filters)  # before sending, so a fast reply is not lost
        try:
            await self.send_message(chat_id, text, **kwargs)
        except BaseException:
            self._listeners.pop((chat_id, user_id), None)
            raise
        return await self._wait((chat_id, user_id), future, timeout)


# ---------------------------------------------------------------- buttons
# Every letter a-z becomes its small capital. Unicode has no small capital "x", so that one stays a plain
# lowercase x (it looks the same size as the others). Capitals are lowercased first, because small caps
# have no capital form: "Send All" -> "ꜱᴇɴᴅ ᴀʟʟ".
_SMALL = str.maketrans("abcdefghijklmnopqrstuvwxyz", "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ")
_PLAIN = str.maketrans("ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡʏᴢ", "abcdefghijklmnopqrstuvwyz")


def _unfancy(text):
    """Turn every other 'font' back into normal letters: 𝐁𝐨𝐥𝐝, 𝘐𝘵𝘢𝘭𝘪𝘤, 𝙼𝚘𝚗𝚘, 𝖲𝖺𝗇𝗌, 𝕕𝕠𝕦𝕓𝕝𝕖, 𝔊𝔬𝔱𝔥𝔦𝔠,
    ｆｕｌｌ-ｗｉｄｔｈ, Ⓒⓘⓡⓒⓛⓔⓓ, 🅂🅀🅄🄰🅁🄴🄳, ˢᵘᵖᵉʳˢᶜʳⁱᵖᵗ ... Only characters that normalise to plain ASCII letters or
    digits are touched, so small caps, emoji and symbols are left alone."""
    out = []
    for c in text:
        if c.isascii() or c == "ℹ":  # an emoji, though Unicode also calls it a letter
            out.append(c)
            continue
        n = unicodedata.normalize("NFKC", c)
        out.append(n if n.isascii() and n.isalnum() else c)
    return "".join(out)


def small_caps(text):
    return _unfancy(text).lower().translate(_SMALL)


_RED = ("close", "cancel", "delete", "remove", "reject", "abort", "unavailable", "❌", "✖", "✗")
_GREEN = ("yes", "accept", "confirm", "download", "watch", "verify", "join", "subscribe",
          "add me", "send all", "get file", "try again", "uploaded", "available", "✅")


def button_style(text, data):
    """Red = close/cancel/delete, green = confirm/get/join, blue = everything else."""
    data = data.decode(errors="ignore") if isinstance(data, bytes) else (data or "")
    if data.startswith("file"):  # a movie called "Cancel" is not a cancel button
        return enums.ButtonStyle.PRIMARY
    words = _unfancy(text).lower().translate(_PLAIN)
    if any(w in words for w in _RED) or data.startswith(("close", "cancel", "delete", "index_cancel")):
        return enums.ButtonStyle.DANGER
    if any(w in words for w in _GREEN):
        return enums.ButtonStyle.SUCCESS
    return enums.ButtonStyle.PRIMARY


def keep_plain(data, text):
    """Buttons that stay as written: file names, filter values (Hindi, Season 1, 720p ...) and font samples."""
    if data.startswith(("file#", "filep#", "style+", "nxt")):
        return True
    if data.startswith("x#"):
        return data.split("#")[2] not in ("all", "keep")
    return data.startswith("m#") and text.startswith("✅")  # a filter button showing the picked value


_original_write = types.InlineKeyboardButton.write


def _styled_write(self, *args, **kwargs):
    button = copy.copy(self)  # only what is sent changes, not the stored object
    if getattr(button, "style", None) in (None, getattr(enums.ButtonStyle, "DEFAULT", None)):
        button.style = button_style(button.text, button.callback_data)
    data = button.callback_data
    data = data.decode(errors="ignore") if isinstance(data, bytes) else (data or "")
    if not keep_plain(data, button.text):
        button.text = small_caps(button.text)
    return _original_write(button, *args, **kwargs)


types.InlineKeyboardButton.write = _styled_write
