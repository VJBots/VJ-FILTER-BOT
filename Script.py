# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

# Every text below is HTML (the bot's default parse mode). Keep the {} / {name} placeholders as they are:
# the code fills them in. Texts shown as a photo caption must stay under 1024 characters.
# Pop-up alerts (ALRT_TXT, OLD_ALRT_TXT, TOP_ALRT_MSG, MVE_NT_FND) are plain text: Telegram shows no HTML there.

class script(object):
    START_TXT = """<b>✨ Welcome, {}!</b>

I'm <b>VJ Filter Bot</b>, your fast movie &amp; series finder 🎬

<blockquote>🔎 Type any title and I find it instantly
📂 Millions of files, always ready
⚡ Quick delivery, clean results</blockquote>

<b>➕ Add me to your group</b> and I'll search the moment a member types a name.

💰 <i>Group owners can earn with shortlinks on every download.</i>"""

    CLONE_START_TXT = """<b>👋 Hey {}!</b>

I'm <a href='https://t.me/{}'>{}</a> 🤖

<blockquote>🔎 Send me the name of a movie or series and I'll search for it.</blockquote>"""

    ABOUT_TXT = """<b>🤖 About VJ Filter Bot</b>

<blockquote>🏷 <b>Name</b> ›  <a href='https://t.me/{}'>{}</a>
👨‍💻 <b>Developer</b> ›  <a href='{}'>Owner</a>
💞 <b>Best friend</b> ›  <a href='tg://settings'>this person</a>
📚 <b>Library</b> ›  <a href='https://github.com/kurigram-org/kurigram'>Kurigram</a>
🐍 <b>Language</b> ›  <a href='https://www.python.org/'>Python 3</a>
🗄 <b>Database</b> ›  <a href='https://www.mongodb.com/'>MongoDB</a>
☁️ <b>Server</b> ›  <a href='https://heroku.com'>Heroku</a>
🏷 <b>Version</b> ›  v2.7.1 (stable)</blockquote>"""

    CLONE_ABOUT_TXT = """<b>🤖 About this bot</b>

<blockquote>🏷 <b>Name</b> ›  {}
💞 <b>Best friend</b> ›  <a href='tg://settings'>this person</a>
🧬 <b>Cloned from</b> ›  <a href='https://t.me/{}'>{}</a>
📚 <b>Library</b> ›  <a href='https://github.com/kurigram-org/kurigram'>Kurigram</a>
🐍 <b>Language</b> ›  <a href='https://www.python.org/'>Python 3</a>
🗄 <b>Database</b> ›  <a href='https://www.mongodb.com/'>MongoDB</a>
🏷 <b>Version</b> ›  v2.7.1 (stable)</blockquote>"""

    CLONE_TXT = """<b>🧬 Clone Mode</b>

Make your very own copy of this bot with /clone

<blockquote>📣 Broadcast to the users of your clone
📂 Millions of files already indexed, nothing to add
⚡ Ready in under a minute</blockquote>"""

    REFERRAL_TXT = """<b>🎁 REFER &amp; EARN</b>

Invite friends and get <b>{reward}</b> of premium, free 💎

<b>🔗 Your link</b>
<code>{link}</code>

<b>📊 Progress</b>
<blockquote>{bar}  {done}/{total}</blockquote>
<i>Only new users who start the bot with your link are counted.</i>"""

    VERIFY_TXT = """<b>🔐 VERIFICATION NEEDED</b>

Hey <b>{user}</b>, verify once to unlock your files 🔓

<blockquote>⏳ Valid for <b>{time}</b></blockquote>"""

    VERIFIED_TXT = """<b>✅ VERIFIED</b>

Hey <b>{user}</b>, you're all set 🎉

<blockquote>⏳ Access for the next <b>{time}</b></blockquote>"""

    MYPLAN_TXT = """<b>💎 YOUR PREMIUM</b>

<blockquote>⏳ <b>Time left</b> ›  {left}
📅 <b>Expires</b> ›  {expiry}</blockquote>"""

    NOPLAN_TXT = """<b>💤 NO ACTIVE PREMIUM</b>

Go premium for no verification, no ads and instant files ⚡

Pick an option below 👇"""

    TRIAL_TXT = """<b>🎉 TRIAL STARTED</b>

<blockquote>💎 Premium is on for <b>5 minutes</b>. Enjoy!</blockquote>"""

    TRIAL_USED_TXT = """<b>⚠️ Trial already used</b>

Tap below to see the premium plans 💎"""

    LOG_TEXT_G = """<b>#NewGroup</b> 🆕

<blockquote>👥 <b>Group</b> ›  {}  (<code>{}</code>)
👤 <b>Members</b> ›  <code>{}</code>
➕ <b>Added by</b> ›  {}</blockquote>"""

    LOG_TEXT_P = """<b>#NewUser</b> 🙋

<blockquote>🆔 <b>ID</b> ›  <code>{}</code>
👤 <b>Name</b> ›  {}</blockquote>"""

    ALRT_TXT = """🚫 Hi {}, this isn't your request. Send your own!"""

    OLD_ALRT_TXT = """⌛ Hi {}, this message is too old. Please send your request again."""

    CUDNT_FND = """😕 I couldn't find anything for {}.
Did you mean one of these? 👇"""

    I_CUDNT = """<b>😕 No files found for</b> <i>{}</i>

<blockquote>✅ Check the spelling on Google, then try again</blockquote>

<b>🎬 Movies</b>
<code>Uncharted</code> · <code>Uncharted 2022</code> · <code>Uncharted En</code>

<b>📺 Series</b>
<code>Loki S01</code> · <code>Loki S01E04</code> · <code>Lucifer S03E24</code>

<i>🚫 Avoid symbols such as ' : ( ! , . / )</i>"""

    MVE_NT_FND = """😕 That movie isn't in the database."""

    TOP_ALRT_MSG = """🔎 Searching the database..."""

    MELCOW_ENG = """<b>👋 Hi {}, welcome to {}!</b> 🎉"""

    SHORTLINK_INFO = """<b>💰 EARN MONEY WITH YOUR GROUP</b>

<blockquote>🔗 Connect a link shortener
📂 Members download files through your link
📈 You earn on every download</blockquote>

🫵 <b>Select your language</b> 👇"""

    REQINFO = """🗑 This message is deleted after 5 minutes. If you don't see your file, check the next page ➡️"""

    SELECT = """🎯 Choose your language, quality, season and episode."""

    SINFO = """📢 Join the channel first, then tap <b>Try again</b>."""

    NORSLTS = """<b>#NoResults</b> ❌

<blockquote>🆔 <b>ID</b> ›  <code>{}</code>
👤 <b>Name</b> ›  {}
💬 <b>Message</b> ›  {}</blockquote>"""

    CAPTION = """<b>📁 {file_name}</b>
💾 <code>{file_size}</code>"""

    TMDB_TEMPLATE_TXT = """<b>🔎 Results for {qurey}</b>

<b>🎬 <a href='{url}'>{title}</a></b> <i>({year})</i>

<blockquote>⭐ <b>Rating</b> ›  {rating} / 10  ({votes} votes)
🎭 <b>Genres</b> ›  {genres}
🗣 <b>Languages</b> ›  <code>{languages}</code>
⏱ <b>Runtime</b> ›  {runtime} min
📅 <b>Released</b> ›  {release_date}
🌍 <b>Countries</b> ›  <code>{countries}</code></blockquote>

⚡ <i>Found in {remaining_seconds}s  ·  Requested by {message.from_user.mention}</i>"""

    PROGRESS_BAR = """\n
<b>✏️ Renaming your file...</b>
<blockquote>🗂 <b>Size</b> ›  {1} | {2}
⏳ <b>Done</b> ›  {0}%
🚀 <b>Speed</b> ›  {3}/s
⏱ <b>Left</b> ›  {4}</blockquote>"""

    RESTART_TXT = """<b>🔄 Bot Restarted!</b>

<blockquote>📅 <b>Date</b> ›  <code>{}</code>
⏰ <b>Time</b> ›  <code>{}</code>
🌐 <b>Timezone</b> ›  <code>Asia/Kolkata</code>
🛠 <b>Build</b> ›  <code>v2.7.1 [ Stable ]</code></blockquote>"""

    LOGO = """
████████╗███████╗███████╗██╗  ██╗    ╔██        ██╗       ██╗
╚═ ██╔══╝██╔════╝██╔════╝██║  ██║     ║██      ██║        ██║
   ██║    █████╗  ██║      ███████║      ║██    ██║         ██║
   ██║    ██╔══╝  ██║      ██╔══██║       ║██  ██║  ╔██     ██║
   ██║    ███████╗███████╗██║  ██║        ║████║   ║████████║
   ╚═╝    ╚══════╝╚══════╝╚═╝  ╚═╝        ╚════╝   ╚════════╝"""

    ENGLISH_INFO = """<b>👋 Hey {message.from_user.mention}!</b>

💰 <b>Now you can earn money on Telegram too.</b>

<blockquote>You need 1 group to earn on Telegram. Add our bot to your group and start earning. The more members your group has, the more you earn.</blockquote>

<b>🚀 How to start</b>
1️⃣ Make this <b>VJ-FILTER-BOT</b> an admin of your group
2️⃣ Add your website and API
<code>/shortlink xtz.in 4b392f8eb6ad711fbe58</code>
3️⃣ Add a tutorial video 👇
<code>/set_tutorial https://t.me/your_channel/1</code>

🎬 <i>Your tutorial video will also be added to your group.</i>"""

    TAMIL_INFO = """<b>👋 ஏய் {message.from_user.mention}!</b>

💰 <b>இப்போது டெலிகிராமிலும் பணம் சம்பாதிக்கலாம்.</b>

<blockquote>டெலிகிராமில் பணம் சம்பாதிக்க உங்களிடம் 1 குழு இருக்க வேண்டும். குழு இருந்தால், எங்கள் போட்டை உங்கள் குழுவில் சேர்த்துப் பணம் சம்பாதிக்கலாம். உங்கள் குழுவில் உறுப்பினர்கள் அதிகமாக இருந்தால், வருமானமும் அதிகரிக்கும்.</blockquote>

<b>🚀 எப்படி தொடங்குவது</b>
1️⃣ இந்த <b>VJ-FILTER-BOT</b> ஐ உங்கள் குழுவில் நிர்வாகியாக்குங்கள்
2️⃣ உங்கள் இணையதளம் மற்றும் API ஐச் சேர்க்கவும்
<code>/shortlink xtz.in 4b392f8eb6ad711fbe58</code>
3️⃣ பயிற்சி வீடியோவைச் சேர்க்கவும் 👇
<code>/set_tutorial https://t.me/your_channel/1</code>

🎬 <i>உங்கள் பயிற்சி வீடியோ உங்கள் குழுவிலும் சேர்க்கப்படும்.</i>"""

    HINDI_INFO = """<b>👋 अरे {message.from_user.mention}!</b>

💰 <b>अब आप टेलीग्राम पर भी पैसे कमा सकते हैं।</b>

<blockquote>टेलीग्राम से पैसे कमाने के लिए आपके पास 1 ग्रुप होना चाहिए। अगर आपके पास ग्रुप है, तो हमारे बॉट को अपने ग्रुप में जोड़कर आप पैसे कमा सकते हैं। आपके ग्रुप में जितने ज़्यादा सदस्य होंगे, आपकी कमाई उतनी ही ज़्यादा होगी।</blockquote>

<b>🚀 कैसे शुरू करें</b>
1️⃣ इस <b>VJ-FILTER-BOT</b> को अपने ग्रुप में एडमिन बनाएँ
2️⃣ अपनी वेबसाइट और API जोड़ें
<code>/shortlink xtz.in 4b392f8eb6ad711fbe58</code>
3️⃣ ट्यूटोरियल वीडियो जोड़ें 👇
<code>/set_tutorial https://t.me/your_channel/1</code>

🎬 <i>आपका ट्यूटोरियल वीडियो आपके ग्रुप में भी जुड़ जाएगा।</i>"""

    TELUGU_INFO = """<b>👋 హే {message.from_user.mention}!</b>

💰 <b>ఇప్పుడు మీరు టెలిగ్రామ్‌లో కూడా డబ్బు సంపాదించవచ్చు.</b>

<blockquote>టెలిగ్రామ్‌లో డబ్బు సంపాదించడానికి మీకు 1 గ్రూప్ ఉండాలి. గ్రూప్ ఉంటే, మా బాట్‌ను మీ గ్రూప్‌కి జోడించి డబ్బు సంపాదించవచ్చు. మీ గ్రూప్‌లో సభ్యులు ఎక్కువైతే, మీ ఆదాయం కూడా పెరుగుతుంది.</blockquote>

<b>🚀 ఎలా ప్రారంభించాలి</b>
1️⃣ ఈ <b>VJ-FILTER-BOT</b> ని మీ గ్రూప్‌లో అడ్మిన్ చేయండి
2️⃣ మీ వెబ్‌సైట్ మరియు API ని జోడించండి
<code>/shortlink xtz.in 4b392f8eb6ad711fbe58</code>
3️⃣ ట్యుటోరియల్ వీడియోను జోడించండి 👇
<code>/set_tutorial https://t.me/your_channel/1</code>

🎬 <i>మీ ట్యుటోరియల్ వీడియో మీ గ్రూప్‌కి కూడా జోడించబడుతుంది.</i>"""

    MALAYALAM_INFO = """<b>👋 ഹേയ് {message.from_user.mention}!</b>

💰 <b>ഇപ്പോൾ നിങ്ങൾക്ക് ടെലിഗ്രാമിലും പണം സമ്പാദിക്കാം.</b>

<blockquote>ടെലിഗ്രാമിൽ പണം സമ്പാദിക്കാൻ നിങ്ങൾക്ക് ഒരു ഗ്രൂപ്പ് ഉണ്ടായിരിക്കണം. ഗ്രൂപ്പ് ഉണ്ടെങ്കിൽ ഞങ്ങളുടെ ബോട്ട് നിങ്ങളുടെ ഗ്രൂപ്പിൽ ചേർത്ത് പണം സമ്പാദിക്കാം. ഗ്രൂപ്പിൽ കൂടുതൽ അംഗങ്ങൾ ഉണ്ടെങ്കിൽ നിങ്ങളുടെ വരുമാനവും കൂടും.</blockquote>

<b>🚀 എങ്ങനെ തുടങ്ങാം</b>
1️⃣ ഈ <b>VJ-FILTER-BOT</b> നെ നിങ്ങളുടെ ഗ്രൂപ്പിൽ അഡ്മിൻ ആക്കുക
2️⃣ നിങ്ങളുടെ വെബ്‌സൈറ്റും API-യും ചേർക്കുക
<code>/shortlink xtz.in 4b392f8eb6ad711fbe58</code>
3️⃣ ട്യൂട്ടോറിയൽ വീഡിയോ ചേർക്കുക 👇
<code>/set_tutorial https://t.me/your_channel/1</code>

🎬 <i>നിങ്ങളുടെ ട്യൂട്ടോറിയൽ വീഡിയോ ഗ്രൂപ്പിലും ചേർക്കപ്പെടും.</i>"""

    GUJARATI_INFO = """<b>👋 અરે {message.from_user.mention}!</b>

💰 <b>હવે તમે ટેલિગ્રામ પર પણ પૈસા કમાઈ શકો છો.</b>

<blockquote>ટેલિગ્રામ પર પૈસા કમાવવા માટે તમારી પાસે 1 ગ્રુપ હોવું જોઈએ. ગ્રુપ હોય તો અમારા બોટને તમારા ગ્રુપમાં ઉમેરીને તમે પૈસા કમાઈ શકો છો. તમારા ગ્રુપમાં જેટલા વધુ સભ્યો, તેટલી વધુ તમારી કમાણી.</blockquote>

<b>🚀 કેવી રીતે શરૂ કરવું</b>
1️⃣ આ <b>VJ-FILTER-BOT</b> ને તમારા ગ્રુપમાં એડમિન બનાવો
2️⃣ તમારી વેબસાઇટ અને API ઉમેરો
<code>/shortlink xtz.in 4b392f8eb6ad711fbe58</code>
3️⃣ ટ્યુટોરિયલ વિડિઓ ઉમેરો 👇
<code>/set_tutorial https://t.me/your_channel/1</code>

🎬 <i>તમારો ટ્યુટોરિયલ વિડિઓ તમારા ગ્રુપમાં પણ ઉમેરાશે.</i>"""

    KANNADA_INFO = """<b>👋 ಹೇ {message.from_user.mention}!</b>

💰 <b>ಈಗ ನೀವು ಟೆಲಿಗ್ರಾಮ್‌ನಲ್ಲಿಯೂ ಹಣ ಗಳಿಸಬಹುದು.</b>

<blockquote>ಟೆಲಿಗ್ರಾಮ್‌ನಲ್ಲಿ ಹಣ ಗಳಿಸಲು ನೀವು 1 ಗ್ರೂಪ್ ಹೊಂದಿರಬೇಕು. ಗ್ರೂಪ್ ಇದ್ದರೆ ನಮ್ಮ ಬೋಟ್ ಅನ್ನು ನಿಮ್ಮ ಗ್ರೂಪ್‌ಗೆ ಸೇರಿಸಿ ಹಣ ಗಳಿಸಬಹುದು. ನಿಮ್ಮ ಗ್ರೂಪ್‌ನಲ್ಲಿ ಹೆಚ್ಚು ಸದಸ್ಯರಿದ್ದರೆ ಆದಾಯವೂ ಹೆಚ್ಚಾಗುತ್ತದೆ.</blockquote>

<b>🚀 ಹೇಗೆ ಪ್ರಾರಂಭಿಸುವುದು</b>
1️⃣ ಈ <b>VJ-FILTER-BOT</b> ಅನ್ನು ನಿಮ್ಮ ಗ್ರೂಪ್‌ನಲ್ಲಿ ಅಡ್ಮಿನ್ ಮಾಡಿ
2️⃣ ನಿಮ್ಮ ವೆಬ್‌ಸೈಟ್ ಮತ್ತು API ಸೇರಿಸಿ
<code>/shortlink xtz.in 4b392f8eb6ad711fbe58</code>
3️⃣ ಟ್ಯುಟೋರಿಯಲ್ ವೀಡಿಯೊ ಸೇರಿಸಿ 👇
<code>/set_tutorial https://t.me/your_channel/1</code>

🎬 <i>ನಿಮ್ಮ ಟ್ಯುಟೋರಿಯಲ್ ವೀಡಿಯೊ ನಿಮ್ಮ ಗ್ರೂಪ್‌ಗೂ ಸೇರಿಸಲಾಗುತ್ತದೆ.</i>"""

    BANGLADESH_INFO = """<b>👋 আরে {message.from_user.mention}!</b>

💰 <b>এখন আপনি টেলিগ্রামেও টাকা আয় করতে পারেন।</b>

<blockquote>টেলিগ্রামে আয় করতে আপনার ১টি গ্রুপ থাকতে হবে। গ্রুপ থাকলে আমাদের বট আপনার গ্রুপে যোগ করে আয় করতে পারেন। গ্রুপে যত বেশি সদস্য থাকবে, আপনার আয় তত বেশি হবে।</blockquote>

<b>🚀 কীভাবে শুরু করবেন</b>
1️⃣ এই <b>VJ-FILTER-BOT</b> কে আপনার গ্রুপে অ্যাডমিন করুন
2️⃣ আপনার ওয়েবসাইট এবং API যোগ করুন
<code>/shortlink xtz.in 4b392f8eb6ad711fbe58</code>
3️⃣ টিউটোরিয়াল ভিডিও যোগ করুন 👇
<code>/set_tutorial https://t.me/your_channel/1</code>

🎬 <i>আপনার টিউটোরিয়াল ভিডিও আপনার গ্রুপেও যোগ হবে।</i>"""

    URDU_INFO = """<b>👋 ارے {message.from_user.mention}!</b>

💰 <b>اب آپ ٹیلیگرام پر بھی پیسے کما سکتے ہیں۔</b>

<blockquote>ٹیلیگرام سے پیسے کمانے کے لیے آپ کے پاس 1 گروپ ہونا چاہیے۔ اگر گروپ ہے تو ہمارے بوٹ کو اپنے گروپ میں شامل کر کے آپ کما سکتے ہیں۔ آپ کے گروپ میں جتنے زیادہ ممبر ہوں گے، آپ کی آمدنی اتنی ہی زیادہ ہوگی۔</blockquote>

<b>🚀 شروع کیسے کریں</b>
1️⃣ اس <b>VJ-FILTER-BOT</b> کو اپنے گروپ میں ایڈمن بنائیں
2️⃣ اپنی ویب سائٹ اور API شامل کریں
<code>/shortlink xtz.in 4b392f8eb6ad711fbe58</code>
3️⃣ ٹیوٹوریل ویڈیو شامل کریں 👇
<code>/set_tutorial https://t.me/your_channel/1</code>

🎬 <i>آپ کی ٹیوٹوریل ویڈیو آپ کے گروپ میں بھی شامل ہو جائے گی۔</i>"""
