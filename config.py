# ============================================================
#   FILL YOUR VALUES HERE, save the file, and start the bot.
#   An environment variable with the same name overrides this file.
#   "" = use the default. Switches take "True" or "False".
#
#   WARNING: these are secrets. Keep your GitHub repo PRIVATE, or
#   leave this file empty and set environment variables on your host.
# ============================================================


# ************************************************************
#   REQUIRED - fill all of these
# ************************************************************

# API ID: Number from my.telegram.org.
API_ID = ''

# API hash: Secret key from my.telegram.org.
API_HASH = ''

# Bot token: Token from @BotFather. A wrong one stops the bot.
BOT_TOKEN = ''

# Admin IDs: Users with admin commands. Separate several with spaces.
# Example: 123456789 987654321
ADMINS = ''

# Log channel: All logs come here: new users and groups, /request, index
# requests and missing files. Bot must be admin.
# Example: -1001234567890
LOG_CHANNEL = ''

# File channels: Files posted here are saved to the database. Bot must
# be admin.
# Example: -1001234567890
FILE_CHANNELS = ''

# Databases: One MongoDB URL, or several separated with spaces.
DATABASE_URIS = ''   # users, groups, settings, filters, premium
FILE_DB_URIS = ''    # indexed files


# ************************************************************
#   OPTIONAL - everything below can be left as it is
# ************************************************************

# ---------- Search ----------
# Auto filter: Bot replies with matching files when someone types a
# movie name in a group. This is the default for groups; each group can
# change it in its own settings.
AUTO_FILTER = 'True'

# Search in private chat: Users can also search files by messaging the
# bot privately.
PM_SEARCH = 'True'

# Results as buttons: ON: each file is a button. OFF: files are listed
# as text links. This is the default for groups; each group can change
# it in its own settings.
RESULT_BUTTONS = ''

# 10 results per page: ON: 10 files per page. OFF: uses the number in
# 'Results per page'. This is the default for groups; each group can
# change it in its own settings.
USE_10_BUTTONS = ''

# Results per page: Files per page when '10 results per page' is OFF,
# and in clone bots.
# Example: 5
BUTTONS_PER_PAGE = ''

# Search in captions: Search the file caption as well as the file name.
USE_CAPTION_FILTER = ''

# Spelling suggestions: When nothing is found, suggest the correct movie
# names. This is the default for groups; each group can change it in its
# own settings.
SPELL_CHECK_REPLY = ''

# Auto spelling correction: Corrects a wrongly typed movie name and
# searches again by itself.
AI_SPELL_CHECK = ''

# Report missing files: Sends a note to the log channel when a search
# finds nothing.
NO_RESULTS_MSG = ''


# ---------- Features ----------
# Movie info and poster: Shows poster, rating and genre from TMDB. Needs
# the TMDB key. This is the default for groups; each group can change it
# in its own settings.
TMDB = ''

# Long movie story: Show up to 800 characters of the story instead of
# 300.
LONG_TMDB_DESCRIPTION = ''

# TMDB key: API key from themoviedb.org, needed for movie info.
TMDB_API_KEY = ''

# Auto delete results: Deletes search results after a few minutes. This
# is the default for groups; each group can change it in its own
# settings.
AUTO_DELETE = 'False'

# Block forwarding: Users cannot forward or save the files. This is the
# default for groups; each group can change it in its own settings.
PROTECT_CONTENT = 'False'

# Welcome message: Greets new members who join a group. This is the
# default for groups; each group can change it in its own settings.
WELCOME_NEW_USERS = ''

# Auto approve join requests: Accepts channel and group join requests
# automatically.
AUTO_APPROVE_MODE = ''

# File links for everyone: ON: any user can create file store links.
# OFF: admins only.
PUBLIC_FILE_STORE = ''

# File rename: Lets users rename files with the bot.
RENAME_MODE = ''

# Stream and download links: Adds watch online and download links. Needs
# 'Stream URL'.
STREAM_MODE = 'False'

# Stream URL: Public web address of your bot's server, used to build
# stream and download links.
# Example: https://my-app.onrender.com
STREAM_URL = ''

# Clone bots: Users can create their own copy of this bot.
CLONE_MODE = 'False'

# Clone file channel: Public channel used to send files for clone bots.
# Username without @.
# Example: MyFileChannel
PUBLIC_FILE_CHANNEL = ''


# ---------- Verify & Shortlinks ----------
# Token verification: Users must pass a shortlink before getting files.
VERIFY = 'False'

# Verification lasts: How long before a user has to verify again.
# Example: 24hour
VERIFY_TIME = '24hour'

# Verify: shortener site: Domain of the shortener used for verification.
# Example: example.com
VERIFY_SHORTLINK_URL = ''

# Verify: shortener API key: API key from that shortener's account page.
VERIFY_SHORTLINK_API = ''

# How-to-verify video: Link to a video that shows users how to verify.
# Example: https://t.me/yourchannel/10
VERIFY_TUTORIAL = ''

# Shortlink on files: File links open through your shortener. This is
# the default for groups; each group can change it in its own settings.
SHORTLINK_MODE = ''

# Files: shortener site: Domain of the shortener used on file links.
# Example: example.com
SHORTLINK_URL = ''

# Files: shortener API key: API key from that shortener's account page.
SHORTLINK_API = ''

# Show tutorial button: Shows a 'how to open the link' button. This is
# the default for groups; each group can change it in its own settings.
SHOW_TUTORIAL_BUTTON = ''

# How-to-open-link video: Video that shows how to open a shortlink.
# Example: https://t.me/yourchannel/11
SHORTLINK_TUTORIAL = ''


# ---------- Premium & Referral ----------
# Premium plans: Turns on paid plans.
PREMIUM_MODE = 'False'

# Payment QR picture: Image link of your payment QR code.
# Example: https://example.com/qr.jpg
PAYMENT_QR = ''

# Plans and payment text: Message with your prices and UPI ID.
PAYMENT_TEXT = ''

# Referral reward: Free premium for inviting new users.
REFERRAL_MODE = 'False'

# Invites needed: Number of new users someone must invite to get the
# reward.
# Example: 20
REFERRAL_COUNT = '20'

# Reward length: How much free premium the reward gives.
# Example: 1month
REFERRAL_PREMIUM_TIME = '1month'


# ---------- Channels & Admins ----------
# Owner ID: The only person who can open this panel. Changing it can
# lock you out.
# Example: 123456789
OWNER_ID = ''

# Inline search users: If filled, only these users and admins can use
# inline search. Empty: everyone.
# Example: 123456789
AUTH_USERS = ''

# File store channels: Channels used by the /batch file store.
# Example: -1001234567890
FILE_STORE_CHANNEL = ''

# Delete channels: Forward a file here to remove it from the database.
# Example: -1001234567890
DELETE_CHANNELS = ''

# Support group ID: In this group the bot only counts results and sends
# no files.
# Example: -1001234567890
SUPPORT_CHAT_ID = ''


# ---------- Branding ----------
# Start pictures: Image links for the /start message. Separate several
# with spaces.
# Example: https://example.com/a.jpg
START_PICTURES = ''

# Owner link: Where the 'Owner' and payment buttons go.
# Example: https://t.me/your_username
OWNER_LINK = ''

# Updates channel link: Where the 'Updates Channel' button goes.
# Example: https://t.me/yourchannel
UPDATES_CHANNEL_LINK = ''

# Group link: Where the 'Group' buttons go.
# Example: https://t.me/yourgroup
GROUP_LINK = ''

# Support group username: Support group username, without @.
# Example: yourgroup
SUPPORT_CHAT = ''

# File name tag: Text added before file names.
# Example: @YourChannel
FILE_PREFIX = ''

# Button popup text: Small popup shown on some button taps.
# Example: Search your own file
BUTTON_ALERT_TEXT = ''

# File caption: Caption under each sent file.
CUSTOM_FILE_CAPTION = ''

# Batch file caption: Caption for files sent by /batch links.
BATCH_FILE_CAPTION = ''

# Movie info layout: Template of the movie info message.
TMDB_TEMPLATE = ''


# ---------- Advanced ----------
# Session name: Name of the bot's login session. Normally leave as is.
# Example: TechVJBot
SESSION = ''

# Database name: MongoDB database name. Changing it hides your old data.
DATABASE_NAME = ''

# Files collection name: Where files are stored. Changing it hides
# indexed files.
COLLECTION_NAME = ''

# Database size limit (MB): New data moves to the next database after
# this size.
# Example: 450
DB_LIMIT_MB = ''

# Inline cache (seconds): How long Telegram remembers inline search
# results.
# Example: 1800
CACHE_TIME = ''

# Max names in movie info: Limits long lists such as cast members.
# Example: 10
MAX_LIST_ITEMS = ''

# Web port: Port of the web server. Your host usually sets it.
# Example: 8080
PORT = ''

# Flood wait limit (seconds): Telegram waits shorter than this are
# handled automatically.
# Example: 60
SLEEP_THRESHOLD = ''

# Keep-alive ping (seconds): How often the bot visits its Stream URL to
# stay awake.
# Example: 1200
PING_INTERVAL = ''
