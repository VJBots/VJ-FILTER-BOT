# ============================================================
#   FILL YOUR VALUES HERE, save the file, and start the bot.
#   An environment variable with the same name overrides this file.
#
#   WARNING: these are secrets. If you write them here, keep your
#   GitHub repo PRIVATE. For a public repo, leave this file empty
#   and set environment variables on your host instead.
# ============================================================

# ---------------- REQUIRED ----------------
API_ID = ""          # number from https://my.telegram.org/apps
API_HASH = ""        # from https://my.telegram.org/apps
BOT_TOKEN = ""       # from @BotFather
ADMINS = ""          # your Telegram user ID (several: separate with spaces)
OWNER_ID = ""        # who can use /panel ("" = first ID in ADMINS)
LOG_CHANNEL = ""     # e.g. -1001234567890 (bot must be admin)
CHANNELS = ""        # file channel IDs, separated with spaces (bot must be admin)

# ---------------- DATABASES (required) ----------------
# Both take one MongoDB URL, or several separated with spaces: "url1 url2 url3"
DATABASE_URIS = ""   # users, groups, settings, filters, premium, etc.
FILE_DB_URIS = ""    # indexed files

# ---------- OPTIONAL: your branding ----------
# Leave "" to keep the default.
OWNER_LNK = ""       # e.g. https://t.me/your_username
CHNL_LNK = ""        # your updates channel link
GRP_LNK = ""         # your group link
SUPPORT_CHAT = ""    # support group username, without @
FILE_PREFIX = ""     # tag added before file names, e.g. @YourChannel
PICS = ""            # start picture URLs, separated with spaces ("" = VJ Filter Bot logo)

# ---------- OPTIONAL: features ----------
# Clone bots (users make their own copy)
CLONE_MODE = "False"
PUBLIC_FILE_CHANNEL = ""   # needed for clones: public channel username without @, only the MAIN bot must be admin there

AUTH_CHANNEL = ""    # force-subscribe channel ID
URL = ""             # public address of your app, needed for stream links
STREAM_MODE = "False"

# Premium (paid plans)
PREMIUM_MODE = "False"
PAYMENT_QR = ""              # your payment QR image URL
PAYMENT_TEXT = ""            # your plans and UPI ID ("" = sample text)

# Referral (free premium for inviting new users)
REFERRAL_MODE = "False"
REFERAL_COUNT = "20"         # invites needed
REFERAL_PREMEIUM_TIME = "1month"

# Token verification (one shortlink)
VERIFY = "False"
VERIFY_SHORTLINK_URL = ""    # shortener domain, e.g. example.com
VERIFY_SHORTLINK_API = ""    # shortener API key
VERIFY_TIME = "24hour"       # ask again after: 30min, 10hour, 1day
VERIFY_TUTORIAL = ""         # "how to verify" video link

AUTO_DELETE = "False"
PROTECT_CONTENT = "False"
