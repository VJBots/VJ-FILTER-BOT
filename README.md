<p align="center"><img src="https://i.ibb.co/dJ0gpJf1/photo-2025-06-16-12-07-05-7516517596376596504.jpg" alt="Tech VJ logo" width="300"></p>
<h1 align="center">VJ FILTER BOT</h1>
<p align="center">Welcome To VJ Filter Bot</p>
<p align="center">A Telegram bot that indexes your channel files and sends them when users search by name.</p>

## ✨ Features

- Auto filter in groups and PM, with language, season, episode, quality and year buttons
- Automatic indexing of new files in your channels
- Manual and global filters
- Force subscribe (normal or request-to-join)
- Stream and download links
- Premium plans
- Refer and earn (separate from premium)
- URL shortener and token verification
- Clone bots, file rename, auto delete, broadcast
- Multiple MongoDB databases for both data and files

## 📋 Before you start

1. Create a bot with [@BotFather](https://t.me/BotFather).
2. Get `API_ID` and `API_HASH` from [my.telegram.org](https://my.telegram.org/apps).
3. Create a free database on [MongoDB](https://www.mongodb.com) and copy its connection string.
4. Create a log channel and a file channel, and make the bot **admin** in both.

## ⚙️ Setup

Open [`config.py`](config.py) and fill in these eight values:

| Variable | What to put |
|---|---|
| `API_ID` | Number from my.telegram.org |
| `API_HASH` | Hash from my.telegram.org |
| `BOT_TOKEN` | Token from @BotFather |
| `ADMINS` | Your user ID (the owner). Separate several with spaces |
| `LOG_CHANNEL` | Log channel ID, like `-1001234567890` |
| `FILE_CHANNELS` | File channel IDs, separated with spaces |
| `DATABASE_URIS` | MongoDB URL(s) for users, settings and other data |
| `FILE_DB_URIS` | MongoDB URL(s) for files |

### 🗄️ Databases

Both database settings accept **one URL or several**, separated by spaces.

```python
DATABASE_URIS = "mongodb+srv://main-1 mongodb+srv://main-2"
FILE_DB_URIS = "mongodb+srv://files-1 mongodb+srv://files-2"
```

- New data goes to the first database. Once it uses `DB_LIMIT_MB` (default 450), new data goes to the next.
- Reads, searches, updates and deletes work across all of them.
- Add new URLs at the end and don't remove one that holds data.
- To use one MongoDB URL for everything, put it in both settings.

## 🚀 Deploy

<details><summary><b>VPS</b></summary>

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPO
cd YOUR_REPO
pip3 install -U -r requirements.txt
nano config.py
python3 bot.py
```
</details>

<details><summary><b>Docker</b></summary>

```bash
docker build -t filterbot .
docker run -d --restart unless-stopped -p 8080:8080 filterbot
```
</details>

<details><summary><b>Render</b></summary>

1. Create a **Web Service** from your repo.
2. Build command: `pip3 install -U -r requirements.txt`
3. Start command: `python3 bot.py`
4. Add an uptime monitor for your app URL if your plan sleeps when idle.
</details>

<details><summary><b>Koyeb / Heroku</b></summary>

Connect your GitHub repo and deploy. Heroku uses the `Procfile`. On Heroku, set `STREAM_URL` to your app address for stream links.
</details>

## 🎨 Optional settings

All of these can go in `config.py` or environment variables.

| Variable | Purpose |
|---|---|
| `OWNER_LINK`, `UPDATES_CHANNEL_LINK`, `GROUP_LINK`, `SUPPORT_CHAT` | Your own links |
| `FILE_PREFIX` | Tag added before file names |
| `START_PICTURES` | Start message pictures |
| `STREAM_URL` | Public address for stream links |
| `STREAM_MODE`, `AUTO_DELETE`, `PROTECT_CONTENT` | Turn features on or off (`True` / `False`) |
| `PREMIUM_MODE` | Paid plans (on by default) |
| `REFERRAL_MODE`, `REFERRAL_COUNT`, `REFERRAL_PREMIUM_TIME` | Free premium for invites (on by default) |
| `PAYMENT_QR`, `PAYMENT_TEXT` | **Change these before selling premium.** The defaults are placeholders |
| `TMDB`, `TMDB_API_KEY` | Movie details and posters |
| `VERIFY`, `SHORTLINK_MODE` | Verification and shortlinks (see `info.py` for their URL and API names) |
| `CLONE_MODE`, `PUBLIC_FILE_CHANNEL` | Let users create clone bots. Clones send files through this public channel, so the main bot must be admin there. |

Every setting and its default is listed in [`info.py`](info.py).

## 🔐 Token verification

Users open one shortlink to unlock files, and are asked again after the time you set. Premium users skip it.

```python
VERIFY = "True"
VERIFY_SHORTLINK_URL = "your-shortener.com"
VERIFY_SHORTLINK_API = "your-api-key"
VERIFY_TIME = "10hour"   # 30min, 10hour, 1day ...
```

## 🤖 Main commands

| Command | Use |
|---|---|
| `/start`, `/help` | Start the bot and see help |
| `/settings` | Group settings |
| `/connect`, `/disconnect` | Manage a group from PM |
| `/filter`, `/filters`, `/del` | Manual filters |
| `/plan` | Premium plans |
| `/refer` | Invite link and progress |
| `/myplan` | Your premium time |
| `/stream` | Stream and download link |

**Admin only:** `/index`, `/stats`, `/broadcast`, `/grp_broadcast`, `/users`, `/chats`, `/ban`, `/unban`, `/delete`, `/deleteall`, `/add_premium`, `/remove_premium`, `/logs`, `/restart`

## 🙏 Credits

**Based on** **[VJ-Filter-Bot](https://github.com/VJBots/VJ-Filter-Bot)** **by** **[Tech VJ](https://youtube.com/@Tech_VJ),** **built on** **[EvaMaria](https://t.me/TeamEvamaria).** **Uses** **[Kurigram](https://github.com/kurigram-org/kurigram).**

## 📄 License

See [LICENSE](LICENSE) (GNU GPL v2).

## 👑 Owner panel

Send `/panel` (or tap **Owner panel** under `/start`). Set `OWNER_ID`, or the first ID in `ADMINS` is the owner.
Change settings, add databases and see stats, then tap **Restart to apply**. `BOT_TOKEN` cannot be changed there.
All features are off by default. If a saved setting locks you out, set the environment variable `PANEL_OVERRIDES=off`.
Clone mode needs only the main bot to be admin in `PUBLIC_FILE_CHANNEL`.
