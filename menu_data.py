"""All user-facing text for the feature menu and the bot command list.

To add a feature: add one entry to FEATURES. To add a command to Telegram's
command menu: add it to one of the *_COMMANDS lists.
Each page is shown as a photo caption, so keep it under 1024 characters.
"""

import re

from info import (ADMINS, CLONE_MODE, RENAME_MODE, STREAM_MODE, AUTO_APPROVE_MODE,
                  PREMIUM_MODE, REFERRAL_MODE, PUBLIC_FILE_STORE)

PER_PAGE = 8

# (id, button label, one-line summary, full explanation, enabled, admin_only)
# `enabled` is False when the owner has switched the feature off.
FEATURES = []


NUMBERS = {str(i): f"{i}\N{VARIATION SELECTOR-16}\N{COMBINING ENCLOSING KEYCAP}" for i in range(1, 10)}


def _style(text):
    """Commands become '▸ /cmd  ›  what it does', numbered steps get emoji numbers."""
    lines = []
    for line in text.split("\n"):
        m = re.match(r"^(/\S+(?: [^-\n]*?)?) - (.+)$", line)
        step = re.match(r"^([1-9])\. (.+)$", line)
        if m:
            line = f"▸ {m.group(1)}  ›  {m.group(2)}"
        elif step:
            line = f"{NUMBERS[step.group(1)]} {step.group(2)}"
        lines.append(line)
    return "\n".join(lines)


def _add(key, label, summary, text, enabled=True, switch="", admin=False):
    text = _style(text)
    if not enabled:
        text += f"\n\n<blockquote>⚠️ Switched off right now. The owner can set <code>{switch}=True</code> to use it.</blockquote>"
    FEATURES.append({"id": key, "label": label, "summary": summary, "text": text, "admin": admin})


_add("search", "🔎 Search", "find movies and series", """Just type a name and I send the files. No command needed.

<b>Good examples</b>
<code>Uncharted 2022</code>
<code>Loki S01E04</code>

Use the buttons under the results to pick language, quality, season or episode.
You can also type my @username in any chat to search from there.""")

_add("tmdb", "🎬 Movie info", "rating, genre and more", """Get details of a movie or series from TMDB.

/tmdb name - example: <code>/tmdb Inception</code>
/search name - same thing""")

_add("auto", "🤖 Auto filter", "files sent automatically", """When a group member types a movie name, I reply with the files.

<b>Set it up</b>
1. Add me to your group as admin.
2. Send /connect in the group.
3. Open /settings and turn Auto Filter on.

<b>Add files (index a channel)</b>
Make me admin there, then send /index and forward the channel's last message.""")

_add("manual", "📝 Filters", "your own auto replies", """Save a reply for a word. When someone types that word, I send your reply.

/filter word reply - add one
/filters - see all
/del word - remove one
/delall - remove all (group owner)

Only admins can add filters.""")

_add("buttons", "🔘 Buttons", "add buttons to filters", """Put clickable buttons inside a filter reply.

<b>Link button</b>
<code>[Join](buttonurl:https://t.me/your_channel)</code>

<b>Pop-up button</b>
<code>[Info](buttonalert:Hello there)</code>""")

_add("connect", "🔗 Connections", "manage a group privately", """Manage your group from my private chat, so the group stays clean.

/connect group_id - link a group
/disconnect - unlink it
/connections - see your groups

Send /id inside the group to get its ID. Only group admins can connect.""")

_add("settings", "⚙️ Settings", "change group options", """For group admins. Connect the group first.

/settings - turn options on or off
/set_template text - change how movie details look""")

_add("fsub", "📢 Force sub", "members must join first", """Ask your group members to join your channel before they get files. Make me admin in that channel.

Send in your group:
/fsub channel_id - turn on (several IDs: leave a space between)
/nofsub - turn off""")

_add("earn", "💰 Earn money", "shortlinks for your group", """Earn from a link shortener when members of your group open files.

<b>Send these in your group</b>
/shortlink site api_key - connect your shortener
/setshortlinkon - turn it on
/setshortlinkoff - turn it off
/shortlink_info - see what is set
/set_tutorial link - add a how-to-download video
/remove_tutorial - remove it

<blockquote>💡 The more members your group has, the more you earn.</blockquote>""")

_add("request", "🙋 Request", "ask for a missing movie", """Can't find something? Send this in the support group:

/request name - example: <code>/request Dune 2021</code>

You can also reply to a message with /request.""")

_add("store", "🗂 File store", "share files with a link", """Turn files into a link you can share.

/link - link for one file
/batch first_link last_link - one link for many posts
/plink and /pbatch - same, but people can't forward the files""" +
     ("" if PUBLIC_FILE_STORE else "\n\nOnly my admins can use these."))

_add("stream", "▶️ Stream", "watch or download online", """Get a watch link and a download link for any file.

Reply to a file with /stream, or send /stream and then the file.""",
     STREAM_MODE, "STREAM_MODE")

_add("rename", "✏️ Rename", "change a file's name", """/rename - then send the file and type the new name

<b>Thumbnail</b>
/set_thumb - set a picture
/view_thumb - see it
/del_thumb - delete it""", RENAME_MODE, "RENAME_MODE")

_add("caption", "🏷 Caption", "caption for renamed files", """/set_caption text - save your caption
/see_caption - see it
/del_caption - delete it

You can use {filename}, {filesize} and {duration} in the text.""", RENAME_MODE, "RENAME_MODE")

_add("song", "🎵 Song", "download a song", """Works in my private chat.

/song name - example: <code>/song vaa vaathi</code>
/mp3 name - same thing""")

_add("video", "📹 YouTube", "download a video", """/video youtube_link - download the video
/mp4 youtube_link - same thing""")

_add("tts", "🔊 Text to voice", "hear your text", """/tts - then send your text, and I reply with audio.""")

_add("telegraph", "🖼 Media link", "photo or video to link", """Works in my private chat.

/telegraph - then send a photo or video under 5 MB, and I give you a link.""")

_add("paste", "📋 Paste", "long text to a link", """/paste your text - get a link to it
You can also reply to a message or text file with /paste.""")

_add("share", "📤 Share text", "share link for a message", """/share - then send your text, and I give you a link that shares it.""")

_add("font", "🔤 Fonts", "stylish text", """Works in my private chat.

/font your text - then tap a style
/ae your text - wide, spaced-out letters""")

_add("sticker", "🌟 Sticker ID", "get a sticker's ID", """Works in my private chat.

/stickerid - then send a sticker.""")

_add("info", "🆔 ID & info", "about users and chats", """/id - your ID or the chat ID
/info - details of a user (reply to them)""")

_add("json", "🧩 Developer", "message data and files", """/json - show a message's raw data (reply to it)
/written name.txt - reply to text to get it as a file
/repo name - search GitHub""")

_add("fun", "🎲 Fun", "small games", """/dice - roll a dice
/dart - throw a dart
/goal - shoot a goal
/luck - try the slot machine
/runs - a random funny line""")

_add("tools", "🛠 Tools", "password, ping, stats", """/genpw 12 - make a password
/alive - check I am running
/ping - check my speed
/stats - how many files and users I have""")

_add("premium", "💎 Premium", "paid plans", """/plan - see premium plans
/myplan - check your plan""", PREMIUM_MODE, "PREMIUM_MODE")

_add("referral", "🎁 Refer & earn", "free premium for invites", """/refer - your invite link and progress
/myplan - check your plan""", REFERRAL_MODE, "REFERRAL_MODE")

_add("clone", "🤝 Clone bot", "make your own bot", """/clone - make your own copy of me
/deleteclone - remove your copy

In your copy, use /settings and /reset.""", CLONE_MODE, "CLONE_MODE")

_add("approve", "✅ Auto approve", "accept join requests", """Add me as admin to your group or channel and I accept join requests automatically. No command needed.""",
     AUTO_APPROVE_MODE, "AUTO_APPROVE_MODE")

# ---- shown to ADMINS only ----
_add("a_users", "👮 Users & chats", "ban, disable, list", """/ban user_id - block a user
/unban user_id - unblock
/disable chat_id - stop working in a chat
/enable chat_id - allow it again
/leave chat_id - leave a chat
/invite chat_id - make an invite link
/users - list users
/chats - list groups""", admin=True)

_add("a_files", "💾 Files", "index and delete", """/index - add a channel's files
/setskip number - skip the first messages
/channel - connected channels
/delete - delete one file
/deletefiles word - delete matching files
/deleteall - delete ALL files""", admin=True)

_add("a_gfilter", "🌍 Global filters", "replies for all groups", """/gfilter word reply - add one
/gfilters - see all
/delg word - remove one
/delallg - remove all""", admin=True)

_add("a_msg", "📣 Messages", "broadcast and send", """/broadcast - reply to a message to send it to all users
/grp_broadcast - same, for all groups
/send user_id - reply to a message to send it to one user""", admin=True)

_add("a_server", "🖥 Server", "logs, premium, restart", """/logs - recent errors
/restart - restart me
/add_premium user_id time - example: <code>/add_premium 123 1month</code>
/remove_premium user_id
/totalrequests - pending join requests
/purgerequests - clear them""", admin=True)


HOME_TEXT = "<b>📚 All Features</b>\n<blockquote>Tap a button to learn how it works 👇</blockquote>\n"


# (command, description) - shown in Telegram's "/" menu
PRIVATE_COMMANDS = [
    ("start", "Start the bot"),
    ("help", "All features, explained"),
    ("tmdb", "Movie or series details"),
    ("connect", "Link your group"),
    ("disconnect", "Unlink your group"),
    ("connections", "Your linked groups"),
    ("settings", "Group settings"),
    ("set_template", "Change movie info layout"),
    ("filter", "Add a filter"),
    ("filters", "List filters"),
    ("del", "Delete a filter"),
    ("delall", "Delete all filters"),
    ("index", "Add a channel's files"),
    ("link", "Link for one file"),
    ("plink", "Protected link for one file"),
    ("batch", "Link for many files"),
    ("pbatch", "Protected link for many files"),
    ("song", "Download a song"),
    ("video", "Download a YouTube video"),
    ("tts", "Text to voice"),
    ("telegraph", "Photo or video to link"),
    ("paste", "Text to link"),
    ("share", "Share link for text"),
    ("font", "Stylish text"),
    ("ae", "Wide text"),
    ("stickerid", "Get a sticker ID"),
    ("id", "Show your ID"),
    ("info", "User details"),
    ("json", "Raw message data"),
    ("written", "Text to file"),
    ("repo", "Search GitHub"),
    ("genpw", "Make a password"),
    ("dice", "Roll a dice"),
    ("dart", "Throw a dart"),
    ("goal", "Shoot a goal"),
    ("luck", "Slot machine"),
    ("runs", "Random funny line"),
    ("stats", "Files and users count"),
    ("ping", "Check speed"),
    ("alive", "Check the bot is running"),
]
if PUBLIC_FILE_STORE is False:
    PRIVATE_COMMANDS = [c for c in PRIVATE_COMMANDS if c[0] not in ("link", "plink", "batch", "pbatch")]
if STREAM_MODE:
    PRIVATE_COMMANDS.append(("stream", "Watch and download links"))
if RENAME_MODE:
    PRIVATE_COMMANDS += [
        ("rename", "Rename a file"), ("set_thumb", "Set thumbnail"), ("view_thumb", "View thumbnail"),
        ("del_thumb", "Delete thumbnail"), ("set_caption", "Set caption"), ("see_caption", "View caption"),
        ("del_caption", "Delete caption"),
    ]
if PREMIUM_MODE:
    PRIVATE_COMMANDS += [("plan", "Premium plans")]
if REFERRAL_MODE:
    PRIVATE_COMMANDS += [("refer", "Refer and earn")]
if PREMIUM_MODE or REFERRAL_MODE:
    PRIVATE_COMMANDS += [("myplan", "Your plan")]
if CLONE_MODE:
    PRIVATE_COMMANDS += [("clone", "Make your own bot"), ("deleteclone", "Delete your clone")]

GROUP_COMMANDS = [
    ("help", "All features, explained"),
    ("request", "Ask for a movie"),
    ("tmdb", "Movie or series details"),
    ("id", "Show IDs"),
    ("info", "User details"),
    ("video", "Download a YouTube video"),
    ("paste", "Text to link"),
    ("dice", "Roll a dice"),
    ("ping", "Check speed"),
]

GROUP_ADMIN_COMMANDS = [
    ("connect", "Link this group to your PM"),
    ("disconnect", "Unlink this group"),
    ("settings", "Group settings"),
    ("filter", "Add a filter"),
    ("filters", "List filters"),
    ("del", "Delete a filter"),
    ("delall", "Delete all filters"),
    ("set_template", "Change movie info layout"),
    ("fsub", "Set force subscribe"),
    ("nofsub", "Remove force subscribe"),
    ("shortlink", "Connect your shortener"),
    ("setshortlinkon", "Turn shortlink on"),
    ("setshortlinkoff", "Turn shortlink off"),
    ("shortlink_info", "See shortlink setup"),
    ("set_tutorial", "Add tutorial video"),
    ("remove_tutorial", "Remove tutorial video"),
] + GROUP_COMMANDS

_OWNER_ONLY = [
    ("broadcast", "Message all users"),
    ("grp_broadcast", "Message all groups"),
    ("send", "Message one user"),
    ("users", "List users"),
    ("chats", "List groups"),
    ("ban", "Ban a user"),
    ("unban", "Unban a user"),
    ("disable", "Disable a chat"),
    ("enable", "Enable a chat"),
    ("leave", "Leave a chat"),
    ("invite", "Make an invite link"),
    ("channel", "Connected channels"),
    ("setskip", "Skip messages while indexing"),
    ("delete", "Delete one file"),
    ("deletefiles", "Delete files by word"),
    ("deleteall", "Delete all files"),
    ("gfilter", "Add a global filter"),
    ("gfilters", "List global filters"),
    ("delg", "Delete a global filter"),
    ("delallg", "Delete all global filters"),
    ("logs", "Recent errors"),
    ("restart", "Restart the bot"),
    ("totalrequests", "Pending join requests"),
    ("purgerequests", "Clear join requests"),
]
if PREMIUM_MODE or REFERRAL_MODE:
    _OWNER_ONLY += [("add_premium", "Give premium"), ("remove_premium", "Remove premium")]

# Telegram allows at most 100 commands per list; admin commands go first so none get cut.
ADMIN_COMMANDS = (PRIVATE_COMMANDS[:2] + _OWNER_ONLY + PRIVATE_COMMANDS[2:])[:100]

CLONE_COMMANDS = [
    ("start", "Start the bot"),
    ("help", "How to use this bot"),
    ("stats", "Files and users count"),
    ("settings", "Bot settings (owner)"),
    ("reset", "Reset settings (owner)"),
    ("broadcast", "Message your users (owner)"),
]
