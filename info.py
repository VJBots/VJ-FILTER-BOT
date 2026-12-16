# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01


import re
import os
import config as _config
import panel_store
from Script import script 

# Values come from config.py; a non-empty environment variable overrides them.
environ = {k: str(v).strip() for k, v in vars(_config).items() if k.isupper() and str(v).strip()}
environ.update({k: v for k, v in os.environ.items() if v.strip()})
panel_store.apply(environ)  # changes made by the owner in the bot

_REQUIRED = ('API_ID', 'API_HASH', 'BOT_TOKEN', 'ADMINS', 'LOG_CHANNEL', 'CHANNELS', 'DATABASE_URIS', 'FILE_DB_URIS')
_missing = [k for k in _REQUIRED if k not in environ]
if _missing:
    raise SystemExit("Missing required values: " + ", ".join(_missing) + ". Fill them in config.py or set them as environment variables.")


def _flag(name, default=False):
    """'True', 'true', '1', 'yes' -> True.  'False', '0', '' -> False  (a plain bool() treats the text "False" as True)."""
    return str(environ.get(name, default)).strip().lower() in ('1', 'true', 'yes', 'on', 'y')


id_pattern = re.compile(r'^.\d+$')

# Bot information
SESSION = environ.get('SESSION', 'TechVJBot')
API_ID = int(environ.get('API_ID', ''))
API_HASH = environ.get('API_HASH', '')
BOT_TOKEN = environ.get('BOT_TOKEN', "")


# This Pictures Is For Start Message Picture, You Can Add Multiple By Giving One Space Between Each.
PICS = (environ.get('PICS', 'https://i.ibb.co/dJ0gpJf1/photo-2025-06-16-12-07-05-7516517596376596504.jpg')).split()


# Admins & Users
ADMINS = [int(admin) if id_pattern.search(admin) else admin for admin in environ.get('ADMINS', '').split()] # For Multiple Id Use One Space Between Each.
# The owner can use /panel. Empty = the first admin.
OWNER_ID = int(environ.get('OWNER_ID') or ADMINS[0])
if OWNER_ID not in ADMINS:
    ADMINS.append(OWNER_ID)
auth_users = [int(user) if id_pattern.search(user) else user for user in environ.get('AUTH_USERS', '').split()]  # For Multiple Id Use One Space Between Each.
AUTH_USERS = (auth_users + ADMINS) if auth_users else []

# This Channel Is For When User Start Your Bot Then Bot Send That User Name And Id In This Log Channel, Same For Group Also.
LOG_CHANNEL = int(environ.get('LOG_CHANNEL', ''))

# This Is File Channel Where You Upload Your File Then Bot Automatically Save It In Database 
CHANNELS = [int(ch) if id_pattern.search(ch) else ch for ch in environ.get('CHANNELS', '').split()]  # For Multiple Id Use One Space Between Each.

# auth_channel means force subscribe channel.
# if REQUEST_TO_JOIN_MODE is true then force subscribe work like request to join fsub, else if false then work like normal fsub.
REQUEST_TO_JOIN_MODE = _flag('REQUEST_TO_JOIN_MODE', False) # Set True Or False
TRY_AGAIN_BTN = _flag('TRY_AGAIN_BTN', False) # Set True Or False (This try again button is only for request to join fsub not for normal fsub)

# This Is Force Subscribe Channel, also known as Auth Channel 
auth_channel = environ.get('AUTH_CHANNEL', '') # give your force subscribe channel id here else leave it blank
AUTH_CHANNEL = int(auth_channel) if auth_channel and id_pattern.search(auth_channel) else None

# This Channel Is For When User Request Any File Name With command or hashtag like - /request or #request
reqst_channel = environ.get('REQST_CHANNEL', '')
REQST_CHANNEL = int(reqst_channel) if reqst_channel and id_pattern.search(reqst_channel) else None

# This Channel Is For Index Request 
INDEX_REQ_CHANNEL = int(environ.get('INDEX_REQ_CHANNEL', LOG_CHANNEL))

# This Is Your Bot Support Group Id , Here Bot Will Not Give File Because This Is Support Group.
support_chat_id = environ.get('SUPPORT_CHAT_ID', '')
SUPPORT_CHAT_ID = int(support_chat_id) if support_chat_id and id_pattern.search(support_chat_id) else None

# This Channel Is For /batch command file store.
FILE_STORE_CHANNEL = [int(ch) for ch in (environ.get('FILE_STORE_CHANNEL', '')).split()]  # For Multiple Id Use One Space Between Each.

# This Channel Is For Delete Index File, Forward Your File In This Channel Which You Want To Delete Then Bot Automatically Delete That File From Database.
DELETE_CHANNELS = [int(dch) if id_pattern.search(dch) else dch for dch in environ.get('DELETE_CHANNELS', '0').split()]  # For Multiple Id Use One Space Between Each.


# MongoDB information
DATABASE_NAME = environ.get('DATABASE_NAME', "techvjclonefilterbot")
COLLECTION_NAME = environ.get('COLLECTION_NAME', 'vjcollection')

# New data moves on to the next database once the current one has used this many MB (MongoDB free tier = 512 MB).
DB_LIMIT_MB = float(environ.get('DB_LIMIT_MB', '450'))

# Premium (paid plans) and Referral (free premium for inviting users) work separately
PREMIUM_MODE = _flag('PREMIUM_MODE', False)
REFERRAL_MODE = _flag('REFERRAL_MODE', False)

REFERAL_COUNT = int(environ.get('REFERAL_COUNT', '20'))  # invites needed for the reward
REFERAL_PREMEIUM_TIME = environ.get('REFERAL_PREMEIUM_TIME', '1month')  # reward: 1day, 1month ...
PAYMENT_QR = environ.get('PAYMENT_QR', 'https://graph.org/file/ce1723991756e48c35aa1.jpg') # payment code picture url.
PAYMENT_TEXT = environ.get('PAYMENT_TEXT', """<b>💎 PREMIUM PLANS</b>

<blockquote>🗓 1 week — ₹30
🗓 1 month — ₹50
🗓 3 months — ₹120
🗓 6 months — ₹220</blockquote>
<b>✨ You get</b>
<blockquote>✅ No verification
✅ No shortlinks or ads
✅ Files delivered directly</blockquote>
💳 UPI: <code>your-upi@bank</code>
📸 Pay, then send the screenshot to the admin.""")


# Clone Information : If Clone Mode Is True Then Bot Clone Other Bots.
CLONE_MODE = _flag('CLONE_MODE', False) # Set True or False
PUBLIC_FILE_CHANNEL = environ.get('PUBLIC_FILE_CHANNEL', '') # Public Channel Username Without @ or without https://t.me/ and only the MAIN bot must be admin (clone bots need not be).


# Links
FILE_PREFIX = environ.get('FILE_PREFIX', '')
GRP_LNK = environ.get('GRP_LNK', 'https://t.me/vj_bot_disscussion')
CHNL_LNK = environ.get('CHNL_LNK', 'https://t.me/vj_bots')
SUPPORT_CHAT = environ.get('SUPPORT_CHAT', 'vj_bot_disscussion') # Support Chat Link Without https:// or @
OWNER_LNK = environ.get('OWNER_LNK', 'https://t.me/kingvj01')

# True Or False
AI_SPELL_CHECK = _flag('AI_SPELL_CHECK', False)
PM_SEARCH = _flag('PM_SEARCH', False)
BUTTON_MODE = _flag('BUTTON_MODE', True)
MAX_BTN = _flag('MAX_BTN', True)
IS_TUTORIAL = _flag('IS_TUTORIAL', False)
TMDB = _flag('TMDB')
TMDB_API_KEY = environ.get('TMDB_API_KEY', '').strip()
AUTO_FFILTER = _flag('AUTO_FFILTER', False)
AUTO_DELETE = _flag('AUTO_DELETE', False)
LONG_TMDB_DESCRIPTION = _flag("LONG_TMDB_DESCRIPTION")
SPELL_CHECK_REPLY = _flag("SPELL_CHECK_REPLY", False)
MELCOW_NEW_USERS = _flag('MELCOW_NEW_USERS', False)
PROTECT_CONTENT = _flag('PROTECT_CONTENT', False)
PUBLIC_FILE_STORE = _flag('PUBLIC_FILE_STORE', False)
NO_RESULTS_MSG = _flag("NO_RESULTS_MSG", False)
USE_CAPTION_FILTER = _flag('USE_CAPTION_FILTER', False)


# Token Verification Info :
VERIFY = _flag('VERIFY', False)
VERIFY_SHORTLINK_URL = environ.get('VERIFY_SHORTLINK_URL', '')
VERIFY_SHORTLINK_API = environ.get('VERIFY_SHORTLINK_API', '')
VERIFY_TUTORIAL = environ.get('VERIFY_TUTORIAL', '')

# How long one verification lasts: 30min, 10hour, 1day ...
def _duration(name, default):
    text = environ.get(name, default).lower().replace(' ', '')
    match = re.fullmatch(r'(\d+)(min|m|hours?|h|days?|d)', text)
    if not match or not int(match[1]):
        raise SystemExit(f"{name} must look like 30min, 10hour or 1day, not {text!r}")
    return int(match[1]) * {'m': 60, 'h': 3600, 'd': 86400}[match[2][0]]


VERIFY_TIME = _duration('VERIFY_TIME', '24hour')  # in seconds


# Shortlink Info
SHORTLINK_MODE = _flag('SHORTLINK_MODE', False) # Set True Or False
SHORTLINK_URL = environ.get('SHORTLINK_URL', '')
SHORTLINK_API = environ.get('SHORTLINK_API', '')
TUTORIAL = environ.get('TUTORIAL', '') # How Open Shortner Link Video Link , Channel Link Where You Upload Your Video.


# Others
CACHE_TIME = int(environ.get('CACHE_TIME', 1800))
MAX_B_TN = environ.get("MAX_B_TN", "5")
PORT = int(environ.get("PORT", "8080"))
MSG_ALRT = environ.get('MSG_ALRT', 'Hello My Dear Friends ❤️')
CUSTOM_FILE_CAPTION = environ.get("CUSTOM_FILE_CAPTION", f"{script.CAPTION}")
BATCH_FILE_CAPTION = environ.get("BATCH_FILE_CAPTION", CUSTOM_FILE_CAPTION)
TMDB_TEMPLATE = environ.get("TMDB_TEMPLATE", f"{script.TMDB_TEMPLATE_TXT}")
MAX_LIST_ELM = environ.get("MAX_LIST_ELM", None)


# Choose Option Settings 
LANGUAGES = ["malayalam", "mal", "tamil", "tam" ,"english", "eng", "hindi", "hin", "telugu", "tel", "kannada", "kan"]
SEASONS = ["season 1", "season 2", "season 3", "season 4", "season 5", "season 6", "season 7", "season 8", "season 9", "season 10"]
EPISODES = ["E01", "E02", "E03", "E04", "E05", "E06", "E07", "E08", "E09", "E10", "E11", "E12", "E13", "E14", "E15", "E16", "E17", "E18", "E19", "E20", "E21", "E22", "E23", "E24", "E25", "E26", "E27", "E28", "E29", "E30", "E31", "E32", "E33", "E34", "E35", "E36", "E37", "E38", "E39", "E40"]
QUALITIES = ["360p", "480p", "720p", "1080p", "1440p", "2160p"]
YEARS = ["1900", "1991", "1992", "1993", "1994", "1995", "1996", "1997", "1998", "1999", "2000", "2001", "2002", "2003", "2004", "2005", "2006", "2007", "2008", "2009", "2010", "2011", "2012", "2013", "2014", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025"]


                           # Don't Remove Credit @VJ_Bots
                           # Subscribe YouTube Channel For Amazing Bot @Tech_VJ
                           # Ask Doubt on telegram @KingVJ01


# Online Stream and Download
STREAM_MODE = environ.get('STREAM_MODE', 'False').strip().lower() in ('true', '1', 'yes', 'on', 'y') # Set True or False

# If Stream Mode Is True Then Fill All Required Variable, If False Then Don't Fill.
MULTI_CLIENT = False
SLEEP_THRESHOLD = int(environ.get('SLEEP_THRESHOLD', '60'))
PING_INTERVAL = int(environ.get("PING_INTERVAL", "1200"))  # 20 minutes
if 'DYNO' in environ:
    ON_HEROKU = True
else:
    ON_HEROKU = False
# Public address of this bot's web server, e.g. https://my-app.onrender.com
# Render and Koyeb provide it automatically; on Heroku / VPS you must set URL.
URL = (environ.get("URL") or environ.get("RENDER_EXTERNAL_URL") or environ.get("KOYEB_PUBLIC_DOMAIN") or "").strip()
# Links are built as f"{URL}watch/..." so it needs a scheme and a trailing slash.
if URL:
    if not URL.startswith(("http://", "https://")):
        URL = "https://" + URL
    URL = URL.rstrip("/") + "/"


# Rename Info : If True Then Bot Rename File Else Not
RENAME_MODE = _flag('RENAME_MODE', False) # Set True or False


# Auto Approve Info : If True Then Bot Approve New Upcoming Join Request Else Not
AUTO_APPROVE_MODE = _flag('AUTO_APPROVE_MODE', False) # Set True or False


# Start Command Reactions
REACTIONS = ["🤝", "😇", "🤗", "😍", "👍", "🎅", "😐", "🥰", "🤩", "😱", "🤣", "😘", "👏", "😛", "😈", "🎉", "⚡️", "🫡", "🤓", "😎", "🏆", "🔥", "🤭", "🌚", "🆒", "👻", "😁"] #don't add any emoji because tg not support all emoji reactions


# Both take any number of MongoDB URLs, separated by a space or comma.
def _urls(name):
    return list(dict.fromkeys(environ[name].replace(',', ' ').split()))


DATABASE_URIS = _urls('DATABASE_URIS')  # everything except files
FILE_DB_URIS = _urls('FILE_DB_URIS')    # indexed files
