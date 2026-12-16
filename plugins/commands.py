# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import os, logging, random, asyncio, datetime, re, sys, json, base64, html
from urllib.parse import quote
from Script import script
from bg import delete_later, spawn, Capped
from kurigram_compat import NO_PREVIEW
from pyrogram import Client, filters, enums
from pyrogram.errors import FloodWait
from pyrogram.types import *
from database.ia_filterdb import drop_all_files, get_file_details, unpack_new_file_id, get_bad_files
from database.users_chats_db import db, delete_all_referal_users, get_referal_users_count, referal_add_user
from database.join_reqs import JoinReqs
from info import FILE_PREFIX, CLONE_MODE, OWNER_LNK, REACTIONS, CHANNELS, REQUEST_TO_JOIN_MODE, TRY_AGAIN_BTN, ADMINS, PREMIUM_MODE, REFERRAL_MODE, VERIFY_TIME, AUTH_CHANNEL, REFERAL_PREMEIUM_TIME, REFERAL_COUNT, PAYMENT_TEXT, PAYMENT_QR, LOG_CHANNEL, PICS, BATCH_FILE_CAPTION, CUSTOM_FILE_CAPTION, PROTECT_CONTENT, CHNL_LNK, GRP_LNK, REQST_CHANNEL, SUPPORT_CHAT, MAX_B_TN, VERIFY, VERIFY_TUTORIAL
from utils import readable_time, get_settings, get_size, is_subscribed, save_group_settings, temp, verify_user, check_token, check_verification, get_token, get_shortlink, get_tutorial, get_seconds
from database.connections_mdb import active_connection
from TechVJ.stream import stream_button
from plugins.pm_filter import settings_keyboard, start_markup, get_request_channel_link
from plugins.files_delete import delete_media
logger = logging.getLogger(__name__)

BATCH_FILES = Capped(200)
join_db = JoinReqs
IMPORTANT_TXT = "<blockquote><b><u>❗️❗️❗️IMPORTANT❗️️❗️❗️</u></b>\n\nᴛʜɪs ᴍᴇssᴀɢᴇ ᴡɪʟʟ ʙᴇ ᴅᴇʟᴇᴛᴇᴅ ɪɴ <b><u>10 mins</u> 🫥 <i></b>(ᴅᴜᴇ ᴛᴏ ᴄᴏᴘʏʀɪɢʜᴛ ɪssᴜᴇs)</i>.\n\n<b><i>ᴘʟᴇᴀsᴇ ғᴏʀᴡᴀʀᴅ ᴛʜɪs ᴍᴇssᴀɢᴇ ᴛᴏ ʏᴏᴜʀ sᴀᴠᴇᴅ ᴍᴇssᴀɢᴇs ᴏʀ ᴀɴʏ ᴘʀɪᴠᴀᴛᴇ ᴄʜᴀᴛ.</i></b></blockquote>"
DELETED_TXT = "<b>✅ ʏᴏᴜʀ ᴍᴇssᴀɢᴇ ɪs sᴜᴄᴄᴇssғᴜʟʟʏ ᴅᴇʟᴇᴛᴇᴅ</b>"
GROUPS = (enums.ChatType.GROUP, enums.ChatType.SUPERGROUP)


async def flood_safe(send, *args, **kwargs):
    while True:
        try:
            return await send(*args, **kwargs)
        except FloodWait as e:
            await asyncio.sleep(e.value)


async def is_group_admin(client, chat_id, user_id):
    if user_id in ADMINS:
        return True
    member = await client.get_chat_member(chat_id, user_id)
    return member.status in (enums.ChatMemberStatus.ADMINISTRATOR, enums.ChatMemberStatus.OWNER)


async def admin_group(client, message):
    """(group id, title) the sender may manage, from the group itself or their /connect in PM."""
    if not message.from_user:
        await message.reply(f"You are anonymous admin. Use /connect {message.chat.id} in PM")
        return None
    if message.chat.type == enums.ChatType.PRIVATE:
        grp_id = await active_connection(str(message.from_user.id))
        if grp_id is None:
            await message.reply_text("I'm not connected to any groups!", quote=True)
            return None
        try:
            title = (await client.get_chat(grp_id)).title
        except Exception:
            await message.reply_text("Make sure I'm present in your group!!", quote=True)
            return None
    elif message.chat.type in GROUPS:
        grp_id, title = message.chat.id, message.chat.title
    else:
        return None
    if not await is_group_admin(client, grp_id, message.from_user.id):
        return None
    return grp_id, title


async def send_start(message):
    mention = message.from_user.mention
    await message.reply_photo(photo=random.choice(PICS), caption=script.START_TXT.format(mention, temp.U_NAME, temp.B_NAME),
                              reply_markup=start_markup(message.from_user.id), parse_mode=enums.ParseMode.HTML)


async def referral_page(user_id):
    """(text, keyboard rows) for the Refer & earn screen."""
    done = await get_referal_users_count(user_id)
    link = f"https://t.me/{temp.U_NAME}?start=VJ-{user_id}"
    filled = min(done * 10 // max(REFERAL_COUNT, 1), 10)
    text = script.REFERRAL_TXT.format(reward=REFERAL_PREMEIUM_TIME, link=link, done=done, total=REFERAL_COUNT,
                                      bar="▰" * filled + "▱" * (10 - filled))
    share = "https://t.me/share/url?url=" + quote(link, safe="")
    return text, [[InlineKeyboardButton("📤 Share my link", url=share)]]


def plan_rows():
    rows = []
    if PREMIUM_MODE:
        rows.append([InlineKeyboardButton("💎 See plans", callback_data="buy_premium")])
    if REFERRAL_MODE:
        rows.append([InlineKeyboardButton("🎁 Refer & earn free", callback_data="referral")])
    return rows


async def needs_verification(client, message):
    """Send the verify prompt and return True if this user must verify first."""
    user = message.from_user
    if not VERIFY or await db.has_premium_access(user.id) or await check_verification(client, user.id):
        return False
    url = await get_token(client, user.id, f"https://telegram.me/{temp.U_NAME}?start=")
    btn = [[InlineKeyboardButton("✅ Verify now", url=url)]]
    if VERIFY_TUTORIAL:
        btn.append([InlineKeyboardButton("❓ How to verify", url=VERIFY_TUTORIAL)])
    await message.reply_text(text=script.VERIFY_TXT.format(user=user.mention, time=readable_time(VERIFY_TIME)),
                             protect_content=True, reply_markup=InlineKeyboardMarkup(btn + plan_rows()))
    return True


async def count_referral(client, message, is_new):
    try:
        referrer = int(message.command[1].split("-", 1)[1])
    except ValueError:
        return await send_start(message)
    user = message.from_user
    if not (REFERRAL_MODE and is_new and referrer != user.id and await referal_add_user(referrer, user.id)):
        return await send_start(message)
    await send_start(message)
    done = await get_referal_users_count(referrer)
    await client.send_message(referrer, f"<b>🎉 {user.mention} joined with your link</b>\n\nProgress: <b>{done}/{REFERAL_COUNT}</b>")
    if done >= REFERAL_COUNT:
        seconds = await get_seconds(REFERAL_PREMEIUM_TIME)
        if seconds > 0:
            start = datetime.datetime.now()
            if await db.has_premium_access(referrer):  # add to the running plan instead of replacing it
                start += await db.check_remaining_uasge(referrer)
            await db.update_user({"id": referrer, "expiry_time": start + datetime.timedelta(seconds=seconds)})
            await delete_all_referal_users(referrer)
            await client.send_message(referrer, f"<b>🏆 Goal reached!</b>\n\nPremium added for <b>{REFERAL_PREMEIUM_TIME}</b>.")


async def send_link(client, message, chat_id, start_arg, delay, settings):
    link = await get_shortlink(chat_id, f"https://telegram.me/{temp.U_NAME}?start={start_arg}")
    btn = [[InlineKeyboardButton('Download now', url=link)]]
    if settings['tutorial']:
        btn.append([InlineKeyboardButton('How to download', url=await get_tutorial(chat_id))])
    text = "<b>✅ ʏᴏᴜʀ ғɪʟᴇ ʀᴇᴀᴅʏ ᴄʟɪᴄᴋ ᴏɴ ᴅᴏᴡɴʟᴏᴀᴅ ɴᴏᴡ ʙᴜᴛᴛᴏɴ ᴛʜᴇɴ ᴏᴘᴇɴ ʟɪɴᴋ ᴛᴏ ɢᴇᴛ ғɪʟᴇ\n\n</b>"
    if PREMIUM_MODE:
        text += "<b>ɪғ ʏᴏᴜ ᴡᴀɴᴛ ᴅɪʀᴇᴄᴛ ғɪʟᴇꜱ ᴡɪᴛʜᴏᴜᴛ ᴀɴʏ ᴏᴘᴇɴɪɴɢ ʟɪɴᴋ ᴀɴᴅ ᴡᴀᴛᴄʜɪɴɢ ᴀᴅs ᴛʜᴇɴ ʙᴜʏ ʙᴏᴛ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ ☺️\n\n💶 ꜱᴇɴᴅ /plan ᴛᴏ ʙᴜʏ ꜱᴜʙꜱᴄʀɪᴘᴛɪᴏɴ</b>"
    notice = await client.send_message(chat_id=message.from_user.id, text=text, reply_markup=InlineKeyboardMarkup(btn))
    delete_later(delay, edit=(notice, DELETED_TXT))

@Client.on_message(filters.command("start") & filters.incoming)
async def start(client, message):
    spawn(message.react(emoji=random.choice(REACTIONS), big=True))
    if message.chat.type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        buttons = [[
            InlineKeyboardButton('Add me to your group', url=f'http://t.me/{temp.U_NAME}?startgroup=true')
        ],[
            InlineKeyboardButton('Support group', url=f'https://t.me/{SUPPORT_CHAT}'),
            InlineKeyboardButton('Movie group', url=GRP_LNK)
        ],[
            InlineKeyboardButton('Join update channel', url=CHNL_LNK)
        ]]
        reply_markup = InlineKeyboardMarkup(buttons)
        await message.reply(script.START_TXT.format(message.from_user.mention if message.from_user else message.chat.title, temp.U_NAME, temp.B_NAME), reply_markup=reply_markup, link_preview_options=NO_PREVIEW)
        if not await db.get_chat(message.chat.id):
            total=await client.get_chat_members_count(message.chat.id)
            await client.send_message(LOG_CHANNEL, script.LOG_TEXT_G.format(message.chat.title, message.chat.id, total, "Unknown"))       
            await db.add_chat(message.chat.id, message.chat.title)
        return 
    is_new = not await db.is_user_exist(message.from_user.id)
    if is_new:
        await db.add_user(message.from_user.id, message.from_user.first_name)
        await client.send_message(LOG_CHANNEL, script.LOG_TEXT_P.format(message.from_user.id, message.from_user.mention))
    if len(message.command) != 2:
        return await send_start(message)

    if message.command[1].startswith("VJ-"):
        return await count_referral(client, message, is_new)

    if AUTH_CHANNEL and not await is_subscribed(client, message):
        try:
            if REQUEST_TO_JOIN_MODE == True:
                invite_link = await client.create_chat_invite_link(chat_id=(int(AUTH_CHANNEL)), creates_join_request=True)
            else:
                invite_link = await client.create_chat_invite_link(int(AUTH_CHANNEL))
        except Exception as e:
            print(e)
            await message.reply_text("Make sure Bot is admin in Forcesub channel")
            return
        try:
            btn = [[InlineKeyboardButton("Backup channel", url=invite_link.invite_link)]]
            if message.command[1] != "subscribe":
                if REQUEST_TO_JOIN_MODE == True:
                    if TRY_AGAIN_BTN == True:
                        try:
                            kk, file_id = message.command[1].split("_", 1)
                            btn.append([InlineKeyboardButton("↻ Try again", callback_data=f"checksub#{kk}#{file_id}")])
                        except (IndexError, ValueError):
                            btn.append([InlineKeyboardButton("↻ Try again", url=f"https://t.me/{temp.U_NAME}?start={message.command[1]}")])
                else:
                    try:
                        kk, file_id = message.command[1].split("_", 1)
                        btn.append([InlineKeyboardButton("↻ Try again", callback_data=f"checksub#{kk}#{file_id}")])
                    except (IndexError, ValueError):
                        btn.append([InlineKeyboardButton("↻ Try again", url=f"https://t.me/{temp.U_NAME}?start={message.command[1]}")])
            if REQUEST_TO_JOIN_MODE == True:
                if TRY_AGAIN_BTN == True:
                    text = "**🕵️ ʏᴏᴜ ᴅᴏ ɴᴏᴛ ᴊᴏɪɴ ᴍʏ ʙᴀᴄᴋᴜᴘ ᴄʜᴀɴɴᴇʟ ғɪʀsᴛ ᴊᴏɪɴ ᴄʜᴀɴɴᴇʟ ᴛʜᴇɴ ᴛʀʏ ᴀɢᴀɪɴ**"
                else:
                    await db.set_msg_command(message.from_user.id, com=message.command[1])
                    text = "**🕵️ ʏᴏᴜ ᴅᴏ ɴᴏᴛ ᴊᴏɪɴ ᴍʏ ʙᴀᴄᴋᴜᴘ ᴄʜᴀɴɴᴇʟ ғɪʀsᴛ ᴊᴏɪɴ ᴄʜᴀɴɴᴇʟ**"
            else:
                text = "**🕵️ ʏᴏᴜ ᴅᴏ ɴᴏᴛ ᴊᴏɪɴ ᴍʏ ʙᴀᴄᴋᴜᴘ ᴄʜᴀɴɴᴇʟ ғɪʀsᴛ ᴊᴏɪɴ ᴄʜᴀɴɴᴇʟ ᴛʜᴇɴ ᴛʀʏ ᴀɢᴀɪɴ**"
            await client.send_message(
                chat_id=message.from_user.id,
                text=text,
                reply_markup=InlineKeyboardMarkup(btn),
                parse_mode=enums.ParseMode.MARKDOWN
            )
            return
        except Exception as e:
            print(e)
            return await message.reply_text("something wrong with force subscribe.")
            
    if message.command[1] in ["subscribe", "error", "okay", "help"]:
        return await send_start(message)
    data = message.command[1]
    try:
        pre, file_id = data.split('_', 1)
    except:
        file_id = data
        pre = ""
    if data.split("-", 1)[0] == "BATCH":
        sts = await message.reply("<b>ᴘʟᴇᴀsᴇ ᴡᴀɪᴛ...</b>")
        file_id = data.split("-", 1)[1]
        msgs = BATCH_FILES.get(file_id)
        if not msgs:
            file = await client.download_media(file_id)
            try: 
                with open(file) as file_data:
                    msgs=json.loads(file_data.read())
            except:
                await sts.edit("FAILED")
                return await client.send_message(LOG_CHANNEL, "UNABLE TO OPEN FILE.")
            os.remove(file)
            BATCH_FILES[file_id] = msgs

        filesarr = []
        for msg in msgs:
            title = msg.get("title")
            size=get_size(int(msg.get("size", 0)))
            f_caption=msg.get("caption", "")
            if BATCH_FILE_CAPTION:
                try:
                    f_caption=BATCH_FILE_CAPTION.format(file_name= '' if title is None else title, file_size='' if size is None else size, file_caption='' if f_caption is None else f_caption)
                except:
                    f_caption=f_caption
            if f_caption is None:
                f_caption = f"{FILE_PREFIX} {title}"
            try:
                sent = await flood_safe(client.send_cached_media, chat_id=message.from_user.id, file_id=msg.get("file_id"),
                                        caption=f_caption, protect_content=msg.get('protect', False), reply_markup=stream_button())
                filesarr.append(sent)
            except Exception as e:
                logger.warning(e)
                continue
            await asyncio.sleep(0.5)
        await sts.delete()
        k = await client.send_message(chat_id = message.from_user.id, text=IMPORTANT_TXT)
        delete_later(600, *filesarr, edit=(k, "<b>✅ ʏᴏᴜʀ ᴍᴇssᴀɢᴇ ɪs sᴜᴄᴄᴇssғᴜʟʟʏ ᴅᴇʟᴇᴛᴇᴅ</b>"))
        return
    
    elif data.split("-", 1)[0] == "DSTORE":
        sts = await message.reply("<b>ᴘʟᴇᴀsᴇ ᴡᴀɪᴛ...</b>")
        b_string = data.split("-", 1)[1]
        decoded = (base64.urlsafe_b64decode(b_string + "=" * (-len(b_string) % 4))).decode("ascii")
        try:
            f_msg_id, l_msg_id, f_chat_id, protect = decoded.split("_", 3)
        except:
            f_msg_id, l_msg_id, f_chat_id = decoded.split("_", 2)
            protect = "/pbatch" if PROTECT_CONTENT else "batch"
        diff = int(l_msg_id) - int(f_msg_id)
        filesarr = []
        async for msg in client.iter_messages(int(f_chat_id), int(l_msg_id), int(f_msg_id)):
            if msg.media:
                media = getattr(msg, msg.media.value)
                file_type = msg.media
                file = getattr(msg, file_type.value)
                size = get_size(int(file.file_size))
                file_name = getattr(media, 'file_name', '')
                f_caption = getattr(msg, 'caption', file_name)
                if BATCH_FILE_CAPTION:
                    try:
                        f_caption=BATCH_FILE_CAPTION.format(file_name=file_name, file_size='' if size is None else size, file_caption=f_caption)
                    except:
                        f_caption = getattr(msg, 'caption', '')
                file_id = file.file_id
                reply_markup = stream_button(msg)
                try:
                    p = await msg.copy(message.chat.id, caption=f_caption, protect_content=True if protect == "/pbatch" else False, reply_markup=reply_markup)
                except FloodWait as e:
                    await asyncio.sleep(e.value)
                    p = await msg.copy(message.chat.id, caption=f_caption, protect_content=True if protect == "/pbatch" else False, reply_markup=reply_markup)
                except:
                    continue
            elif msg.empty:
                continue
            else:
                try:
                    p = await msg.copy(message.chat.id, protect_content=True if protect == "/pbatch" else False)
                except FloodWait as e:
                    await asyncio.sleep(e.value)
                    p = await msg.copy(message.chat.id, protect_content=True if protect == "/pbatch" else False)
                except:
                    continue
            filesarr.append(p)
            await asyncio.sleep(0.5)
        await sts.delete()
        k = await client.send_message(chat_id = message.from_user.id, text=IMPORTANT_TXT)
        delete_later(600, *filesarr, edit=(k, "<b>✅ ʏᴏᴜʀ ᴍᴇssᴀɢᴇ ɪs sᴜᴄᴄᴇssғᴜʟʟʏ ᴅᴇʟᴇᴛᴇᴅ</b>"))
        return

    elif data.split("-", 1)[0] == "verify":
        userid = data.split("-", 2)[1]
        token = data.split("-", 3)[2]
        if str(message.from_user.id) != str(userid):
            return await message.reply_text(text="<b>ɪɴᴠᴀʟɪᴅ ʟɪɴᴋ ᴏʀ ᴇxᴘɪʀᴇᴅ ʟɪɴᴋ</b>", protect_content=True)
        is_valid = await check_token(client, userid, token)
        if is_valid == True:
            await verify_user(client, userid, token)
            await message.reply_text(script.VERIFIED_TXT.format(user=message.from_user.mention, time=readable_time(VERIFY_TIME)),
                                     protect_content=True)
            return
        else:
            return await message.reply_text(text="<b>ɪɴᴠᴀʟɪᴅ ʟɪɴᴋ ᴏʀ ᴇxᴘɪʀᴇᴅ ʟɪɴᴋ</b>", protect_content=True)
            
    if data.startswith("sendfiles"):
        chat_id = int(file_id.rsplit("-", 1)[0])
        userid = message.from_user.id if message.from_user else None
        settings = await get_settings(chat_id)
        pre = 'allfilesp' if settings['file_secure'] else 'allfiles'
        return await send_link(client, message, chat_id, f"{pre}_{file_id}", 300, settings)

    elif data.startswith("short"):
        user = message.from_user.id
        chat_id = temp.SHORT.get(user)
        if chat_id is None:
            return await message.reply_text(text="<b>Please Search Again in Group</b>")
        settings = await get_settings(chat_id)
        pre = 'filep' if settings['file_secure'] else 'file'
        return await send_link(client, message, chat_id, f"{pre}_{file_id}", 1200, settings)

    elif data.startswith("all"):
        files = temp.GETALL.get(file_id)
        if not files:
            return await message.reply('<b><i>No such file exist.</b></i>')
        filesarr = []
        if await needs_verification(client, message):
            return
        for file in files:
            file_id = file["file_id"]
            title = file["file_name"]
            size=get_size(file["file_size"])
            f_caption=file["caption"]
            if CUSTOM_FILE_CAPTION:
                try:
                    f_caption=CUSTOM_FILE_CAPTION.format(file_name= '' if title is None else title, file_size='' if size is None else size, file_caption='' if f_caption is None else f_caption)
                except:
                    f_caption=f_caption
            if f_caption is None:
                f_caption = f"{FILE_PREFIX} {' '.join(filter(lambda x: not x.startswith('[') and not x.startswith('@'), file['file_name'].split()))}"
            msg = await flood_safe(client.send_cached_media, chat_id=message.from_user.id, file_id=file_id,
                                   caption=f_caption, protect_content=pre == 'allfilesp', reply_markup=stream_button())
            filesarr.append(msg)
        k = await client.send_message(chat_id = message.from_user.id, text=IMPORTANT_TXT)
        delete_later(600, *filesarr, edit=(k, "<b>✅ ʏᴏᴜʀ ᴍᴇssᴀɢᴇ ɪs sᴜᴄᴄᴇssғᴜʟʟʏ ᴅᴇʟᴇᴛᴇᴅ</b>"))
        return    
        
    elif data.startswith("files"):
        user = message.from_user.id
        chat_id = temp.SHORT.get(user)
        if chat_id is None:
            return await message.reply_text(text="<b>Please Search Again in Group</b>")
        settings = await get_settings(chat_id)
        pre = 'filep' if settings['file_secure'] else 'file'
        if settings['is_shortlink'] and not await db.has_premium_access(user):
            return await send_link(client, message, chat_id, f"{pre}_{file_id}", 1200, settings)
    user = message.from_user.id
    files_ = await get_file_details(file_id)           
    if not files_:
        try:
            pre, file_id = base64.urlsafe_b64decode(data + "=" * (-len(data) % 4)).decode("ascii").split("_", 1)
            if await needs_verification(client, message):
                return
            reply_markup = stream_button()
            msg = await client.send_cached_media(
                chat_id=message.from_user.id,
                file_id=file_id,
                protect_content=True if pre == 'filep' else False,
                reply_markup=reply_markup
            )
            filetype = msg.media
            file = getattr(msg, filetype.value)
            title = file.file_name
            size=get_size(file.file_size)
            f_caption = f"{FILE_PREFIX} <code>{title}</code>"
            if CUSTOM_FILE_CAPTION:
                try:
                    f_caption=CUSTOM_FILE_CAPTION.format(file_name= '' if title is None else title, file_size='' if size is None else size, file_caption='')
                except:
                    return
            await msg.edit_caption(caption=f_caption)
            btn = [[InlineKeyboardButton("✅ Get file again ✅", callback_data=f'del#{file_id}')]]
            k = await msg.reply(text=IMPORTANT_TXT)
            delete_later(600, msg, edit=(k, "<b>✅ ʏᴏᴜʀ ᴍᴇssᴀɢᴇ ɪs sᴜᴄᴄᴇssғᴜʟʟʏ ᴅᴇʟᴇᴛᴇᴅ ɪғ ʏᴏᴜ ᴡᴀɴᴛ ᴀɢᴀɪɴ ᴛʜᴇɴ ᴄʟɪᴄᴋ ᴏɴ ʙᴇʟᴏᴡ ʙᴜᴛᴛᴏɴ</b>"), markup=InlineKeyboardMarkup(btn))
            return
        except Exception as e:
            logger.warning(e)
        return await message.reply('No such file exist.')
    files = files_
    title = files["file_name"]
    size=get_size(files["file_size"])
    f_caption=files["caption"]
    if CUSTOM_FILE_CAPTION:
        try:
            f_caption=CUSTOM_FILE_CAPTION.format(file_name= '' if title is None else title, file_size='' if size is None else size, file_caption='' if f_caption is None else f_caption)
        except:
            f_caption=f_caption
    if f_caption is None:
        f_caption = f"{FILE_PREFIX} {' '.join(filter(lambda x: not x.startswith('[') and not x.startswith('@'), files['file_name'].split()))}"
    if await needs_verification(client, message):
        return
    reply_markup = stream_button()
    msg = await client.send_cached_media(
        chat_id=message.from_user.id,
        file_id=file_id,
        caption=f_caption,
        protect_content=True if pre == 'filep' else False,
        reply_markup=reply_markup
    )
    btn = [[InlineKeyboardButton("✅ Get file again ✅", callback_data=f'del#{file_id}')]]
    k = await msg.reply(text=IMPORTANT_TXT)
    delete_later(600, msg, edit=(k, "<b>✅ ʏᴏᴜʀ ᴍᴇssᴀɢᴇ ɪs sᴜᴄᴄᴇssғᴜʟʟʏ ᴅᴇʟᴇᴛᴇᴅ ɪғ ʏᴏᴜ ᴡᴀɴᴛ ᴀɢᴀɪɴ ᴛʜᴇɴ ᴄʟɪᴄᴋ ᴏɴ ʙᴇʟᴏᴡ ʙᴜᴛᴛᴏɴ</b>"), markup=InlineKeyboardMarkup(btn))
    return   

@Client.on_message(filters.command('channel') & filters.user(ADMINS))
async def channel_info(bot, message):
    text = '📑 **Indexed channels/groups**\n'
    for chat in await asyncio.gather(*map(bot.get_chat, CHANNELS)):
        if chat.username:
            text += '\n@' + chat.username
        else:
            text += '\n' + (chat.title or chat.first_name)

    text += f'\n\n**Total:** {len(CHANNELS)}'

    if len(text) < 4096:
        await message.reply(text)
    else:
        file = 'Indexed channels.txt'
        with open(file, 'w') as f:
            f.write(text)
        await message.reply_document(file)
        os.remove(file)


@Client.on_message(filters.command('logs') & filters.user(ADMINS))
async def log_file(bot, message):
    try:
        await message.reply_document('TELEGRAM BOT.LOG')
    except Exception as e:
        await message.reply(str(e))

@Client.on_message(filters.command('delete') & filters.user(ADMINS))
async def delete(bot, message):
    reply = await bot.ask(message.from_user.id, "Now Send Me Media Which You Want to delete")
    if reply.media:
        msg = await message.reply("Processing...⏳", quote=True)
    else:
        await message.reply('Send Me Video, File Or Document.', quote=True)
        return

    media = reply.document or reply.video or reply.audio
    if not media:
        return await msg.edit('This is not supported file format')
    deleted = await delete_media(media)
    await msg.edit('File is successfully deleted from database' if deleted else 'File not found in database')


@Client.on_message(filters.command('deleteall') & filters.user(ADMINS))
async def delete_all_index(bot, message):
    await message.reply_text(
        'This will delete all indexed files.\nDo you want to continue??',
        reply_markup=InlineKeyboardMarkup(
            [[
                InlineKeyboardButton(text="YES", callback_data="autofilter_delete")
            ],[
                InlineKeyboardButton(text="CANCEL", callback_data="close_data")
            ]]
        ),
        quote=True,
    )


@Client.on_callback_query(filters.regex(r'^autofilter_delete'))
async def delete_all_index_confirm(bot, query):
    if query.from_user.id not in ADMINS:
        return await query.answer("Only bot admins can do this!", show_alert=True)
    await asyncio.to_thread(drop_all_files)
    await query.answer('Piracy Is Crime')
    await query.message.edit('Succesfully Deleted All The Indexed Files.')


@Client.on_message(filters.command('settings'))
async def settings(client, message):
    group = await admin_group(client, message)
    if not group:
        return
    grp_id, title = group
    chat_type = message.chat.type

    settings = await get_settings(grp_id)  # missing keys are filled with defaults

    if settings is not None:
        reply_markup = settings_keyboard(settings, grp_id)
        btn = [[
            InlineKeyboardButton("Open Here ↓", callback_data=f"opnsetgrp#{grp_id}"),
            InlineKeyboardButton("Open In PM ⇲", callback_data=f"opnsetpm#{grp_id}")
        ]]
        if chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
            await message.reply_text(
                text="<b>Dᴏ ʏᴏᴜ ᴡᴀɴᴛ ᴛᴏ ᴏᴘᴇɴ sᴇᴛᴛɪɴɢs ʜᴇʀᴇ ?</b>",
                reply_markup=InlineKeyboardMarkup(btn),
                link_preview_options=NO_PREVIEW,
                parse_mode=enums.ParseMode.HTML,
                reply_to_message_id=message.id
            )
        else:
            await message.reply_text(
                text=f"<b>Cʜᴀɴɢᴇ Yᴏᴜʀ Sᴇᴛᴛɪɴɢs Fᴏʀ {title} As Yᴏᴜʀ Wɪsʜ ⚙</b>",
                reply_markup=reply_markup,
                link_preview_options=NO_PREVIEW,
                parse_mode=enums.ParseMode.HTML,
                reply_to_message_id=message.id
            )


@Client.on_message(filters.command('set_template'))
async def save_template(client, message):
    group = await admin_group(client, message)
    if not group:
        return
    if len(message.command) < 2:
        return await message.reply("No Input!!")
    grp_id, title = group
    template = message.text.html.split(None, 1)[1]
    await save_group_settings(grp_id, 'template', template)
    await message.reply(f"Successfully changed template for {title} to\n\n{template}")


@Client.on_message((filters.command(["request", "Request"]) | filters.regex("#request") | filters.regex("#Request")) & filters.group)
async def requests(bot, message):
    if REQST_CHANNEL is None or not message.from_user:
        return  # Must add REQST_CHANNEL to use this feature
    target = message.reply_to_message or message
    content = target.text or target.caption or ""
    if not message.reply_to_message:
        content = re.sub(r"[#/]request(@\w+)?", "", content, flags=re.IGNORECASE).strip()
    if len(content) < 3:
        return await message.reply_text("<b>You must type about your request [Minimum 3 Characters]. Requests can't be empty.</b>")
    reporter = message.from_user.id
    try:
        btn = [[InlineKeyboardButton('View Request', url=target.link),
                InlineKeyboardButton('Show Options', callback_data=f'show_option#{reporter}')]]
        post = await bot.send_message(chat_id=REQST_CHANNEL, text=f"<b>𝖱𝖾𝗉𝗈𝗋𝗍𝖾𝗋 : {message.from_user.mention} ({reporter})\n\n𝖬𝖾𝗌𝗌𝖺𝗀𝖾 : {html.escape(content)}</b>", reply_markup=InlineKeyboardMarkup(btn))
        btn = [[InlineKeyboardButton('Join Channel', url=await get_request_channel_link(bot)),
                InlineKeyboardButton('View Request', url=post.link)]]
        await message.reply_text("<b>Your request has been added! Please wait for some time.\n\nJoin Channel First & View Request</b>", reply_markup=InlineKeyboardMarkup(btn))
    except Exception as e:
        await message.reply_text(f"Error: {e}")

@Client.on_message(filters.command("send") & filters.user(ADMINS))
async def send_msg(bot, message):
    if message.reply_to_message:
        if len(message.command) < 2:
            return await message.reply_text("<b>Give a user id. Example: reply with /send 123456</b>")
        target_id = message.command[1]
        success = False
        try:
            user = await bot.get_users(target_id)
            if await db.is_user_exist(user.id):
                await message.reply_to_message.copy(int(user.id))
                success = True
            if success:
                await message.reply_text(f"<b>Your message has been successfully send to {user.mention}.</b>")
            else:
                await message.reply_text("<b>This user didn't started this bot yet !</b>")
        except Exception as e:
            await message.reply_text(f"<b>Error: {e}</b>")
    else:
        await message.reply_text("<b>Use this command as a reply to any message using the target chat id. For eg: /send userid</b>")

@Client.on_message(filters.command("deletefiles") & filters.user(ADMINS))
async def deletemultiplefiles(bot, message):
    chat_type = message.chat.type
    if chat_type != enums.ChatType.PRIVATE:
        return await message.reply_text(f"<b>Hey {message.from_user.mention}, This command won't work in groups. It only works on my PM !</b>")
    else:
        pass
    try:
        keyword = message.text.split(" ", 1)[1]
    except:
        return await message.reply_text(f"<b>Hey {message.from_user.mention}, Give me a keyword along with the command to delete files.</b>")
    if len(f"killfilesdq#{keyword}".encode()) > 64:
        return await message.reply_text("That keyword is too long. Use a shorter one.")
    k = await bot.send_message(chat_id=message.chat.id, text=f"<b>Fetching Files for your query {keyword} on DB... Please wait...</b>")
    files, total = await get_bad_files(keyword)
    await k.delete()
    #await k.edit_text(f"<b>Found {total} files for your query {keyword} !\n\nFile deletion process will start in 5 seconds !</b>")
    #await asyncio.sleep(5)
    btn = [[
       InlineKeyboardButton("Yes, Continue !", callback_data=f"killfilesdq#{keyword}")
    ],[
       InlineKeyboardButton("No, Abort operation !", callback_data="close_data")
    ]]
    await message.reply_text(
        text=f"<b>Found {total} files for your query {keyword} !\n\nDo you want to delete?</b>",
        reply_markup=InlineKeyboardMarkup(btn),
        parse_mode=enums.ParseMode.HTML
    )

@Client.on_message(filters.command("shortlink"))
async def shortlink(bot, message):
    userid = message.from_user.id if message.from_user else None
    if not userid:
        return await message.reply("<b>🕵️ Anonymous admin</b>\n\n<blockquote>Turn off anonymous admin, then send this command again.</blockquote>")
    chat_type = message.chat.type
    if chat_type == enums.ChatType.PRIVATE:
        return await message.reply_text(
            f"<b>💰 Earn money with your group</b>\n\n"
            f"Hey {message.from_user.mention}, this command works in groups only.\n\n"
            f"<b>🚀 How to connect a shortener</b>\n"
            f"1️⃣ Add me to your group with full admin rights\n"
            f"2️⃣ Send this in your group:\n"
            f"<code>/shortlink your_shortener_website your_shortener_api</code>\n\n"
            f"<b>📌 Example</b>\n<code>/shortlink kpslink.in e3d82cdf8f9f4783c42170b515d1c271fb1c4500</code>\n\n"
            f"<blockquote>✅ That's it! Enjoy earning 💲\n⭐ Trusted site: https://kpslink.in</blockquote>\n\n"
            f"❓ Any doubt? Ask here ›  {OWNER_LNK}")
    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grpid = message.chat.id
        title = message.chat.title
    else:
        return
    data = message.text
    userid = message.from_user.id
    user = await bot.get_chat_member(grpid, userid)
    if user.status != enums.ChatMemberStatus.ADMINISTRATOR and user.status != enums.ChatMemberStatus.OWNER and userid not in ADMINS:
        return await message.reply_text("<b>🚫 No access</b>\n\n<blockquote>Add me to your own group as admin, then try this command there.\nFor more help, message me in PM.</blockquote>")
    else:
        pass
    try:
        command, shortlink_url, api = data.split(" ")
    except:
        return await message.reply_text("<b>⚠️ Command incomplete</b>\n\n<blockquote>Send the shortener website and its API with the command.</blockquote>\n\n<b>📌 Format</b>\n<code>/shortlink kpslink.in e3d82cdf8f9f4783c42170b515d1c271fb1c4500</code>")
    reply = await message.reply_text("<b>⏳ Please wait…</b>")
    shortlink_url = re.sub(r"https?://?", "", shortlink_url)
    shortlink_url = re.sub(r"[:/]", "", shortlink_url)
    await save_group_settings(grpid, 'shortlink', shortlink_url)
    await save_group_settings(grpid, 'shortlink_api', api)
    await save_group_settings(grpid, 'is_shortlink', True)
    await reply.edit_text(f"<b>✅ Shortlink connected</b>\n\n<blockquote>👥 <b>Group</b> ›  {title}\n🌐 <b>Website</b> ›  <code>{shortlink_url}</code>\n🔑 <b>API</b> ›  <code>{api}</code></blockquote>\n\n💰 You will now earn on every file download.")
    
@Client.on_message(filters.command("setshortlinkoff"))
async def offshortlink(bot, message):
    chat_type = message.chat.type
    if chat_type == enums.ChatType.PRIVATE:
        return await message.reply_text("<b>👥 Groups only</b>\n\n<blockquote>Use this command in your own group.</blockquote>")
    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grpid = message.chat.id
    else:
        return
    userid = message.from_user.id
    user = await bot.get_chat_member(grpid, userid)
    if user.status != enums.ChatMemberStatus.ADMINISTRATOR and user.status != enums.ChatMemberStatus.OWNER and userid not in ADMINS:
        return await message.reply_text("<b>🚫 No access</b>\n\n<blockquote>Add me to your own group as admin, then try this command there.\nFor more help, message me in PM.</blockquote>")
    else:
        pass
    await save_group_settings(grpid, 'is_shortlink', False)
    return await message.reply_text("<b>⏸ Shortlink turned off</b>")
    
@Client.on_message(filters.command("setshortlinkon"))
async def onshortlink(bot, message):
    chat_type = message.chat.type
    if chat_type == enums.ChatType.PRIVATE:
        return await message.reply_text("<b>👥 Groups only</b>\n\n<blockquote>Use this command in your own group.</blockquote>")
    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grpid = message.chat.id
    else:
        return
    userid = message.from_user.id
    user = await bot.get_chat_member(grpid, userid)
    if user.status != enums.ChatMemberStatus.ADMINISTRATOR and user.status != enums.ChatMemberStatus.OWNER and userid not in ADMINS:
        return await message.reply_text("<b>🚫 No access</b>\n\n<blockquote>Add me to your own group as admin, then try this command there.\nFor more help, message me in PM.</blockquote>")
    else:
        pass
    settings = await get_settings(grpid)
    if not settings['shortlink']:
        return await message.reply_text("<b>⚠️ No shortener yet</b>\n\n<blockquote>Add your shortlink website and API with /shortlink first, then turn it on.</blockquote>")
    await save_group_settings(grpid, 'is_shortlink', True)
    return await message.reply_text("<b>✅ Shortlink turned on</b> 💰")

@Client.on_message(filters.command("shortlink_info"))
async def showshortlink(bot, message):
    userid = message.from_user.id if message.from_user else None
    if not userid:
        return await message.reply("<b>🕵️ Anonymous admin</b>\n\n<blockquote>Turn off anonymous admin, then send this command again.</blockquote>")
    chat_type = message.chat.type
    if chat_type == enums.ChatType.PRIVATE:
        return await message.reply_text(f"<b>👥 Groups only</b>\n\n<blockquote>Hey {message.from_user.mention}, try this command in your own group.</blockquote>")
    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grpid = message.chat.id
    else:
        return
    chat_id=message.chat.id
    userid = message.from_user.id
    user = await bot.get_chat_member(grpid, userid)
    if user.status != enums.ChatMemberStatus.ADMINISTRATOR and user.status != enums.ChatMemberStatus.OWNER and userid not in ADMINS:
        return await message.reply_text("<b>🚫 Admins only</b>\n\n<blockquote>This command works for the group owner and admins.</blockquote>")
    else:
        settings = await get_settings(chat_id) #fetching settings for group
        if 'shortlink' in settings.keys() and 'tutorial' in settings.keys():
            su = settings['shortlink']
            sa = settings['shortlink_api']
            st = settings['tutorial']
            return await message.reply_text(f"<b>💰 Earning setup</b>\n\n<blockquote>🌐 <b>Website</b> ›  <code>{su}</code>\n🔑 <b>API</b> ›  <code>{sa}</code>\n🎬 <b>Tutorial</b> ›  <code>{st}</code></blockquote>")
        elif 'shortlink' in settings.keys() and 'tutorial' not in settings.keys():
            su = settings['shortlink']
            sa = settings['shortlink_api']
            return await message.reply_text(f"<b>💰 Earning setup</b>\n\n<blockquote>🌐 <b>Website</b> ›  <code>{su}</code>\n🔑 <b>API</b> ›  <code>{sa}</code>\n🎬 <b>Tutorial</b> ›  not connected</blockquote>\n\n💡 Add one with /set_tutorial")
        elif 'shortlink' not in settings.keys() and 'tutorial' in settings.keys():
            st = settings['tutorial']
            return await message.reply_text(f"<b>💰 Earning setup</b>\n\n<blockquote>🌐 <b>Website</b> ›  not connected\n🎬 <b>Tutorial</b> ›  <code>{st}</code></blockquote>\n\n💡 Connect a shortener with /shortlink")
        else:
            return await message.reply_text("<b>💰 Earning setup</b>\n\n<blockquote>🌐 Shortener ›  not connected\n🎬 Tutorial ›  not connected</blockquote>\n\n💡 Use /shortlink and /set_tutorial")
        

@Client.on_message(filters.command("set_tutorial"))
async def settutorial(bot, message):
    userid = message.from_user.id if message.from_user else None
    if not userid:
        return await message.reply("<b>🕵️ Anonymous admin</b>\n\n<blockquote>Turn off anonymous admin, then send this command again.</blockquote>")
    chat_type = message.chat.type
    if chat_type == enums.ChatType.PRIVATE:
        return await message.reply_text("<b>👥 Groups only</b>\n\n<blockquote>Try this command in your own group.</blockquote>")
    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grpid = message.chat.id
        title = message.chat.title
    else:
        return
    userid = message.from_user.id
    user = await bot.get_chat_member(grpid, userid)
    if user.status != enums.ChatMemberStatus.ADMINISTRATOR and user.status != enums.ChatMemberStatus.OWNER and userid not in ADMINS:
        return
    else:
        pass
    if len(message.command) == 1:
        return await message.reply("<b>⚠️ Tutorial link missing</b>\n\n<b>📌 Usage</b>\n<code>/set_tutorial your_tutorial_link</code>")
    elif len(message.command) == 2:
        reply = await message.reply_text("<b>⏳ Please wait…</b>")
        tutorial = message.command[1]
        await save_group_settings(grpid, 'tutorial', tutorial)
        await save_group_settings(grpid, 'is_tutorial', True)
        await reply.edit_text(f"<b>✅ Tutorial added</b>\n\n<blockquote>👥 <b>Group</b> ›  {title}\n🎬 <b>Link</b> ›  <code>{tutorial}</code></blockquote>")
    else:
        return await message.reply("<b>⚠️ Wrong format</b>\n\n<b>📌 Usage</b>\n<code>/set_tutorial your_tutorial_link</code>")

@Client.on_message(filters.command("remove_tutorial"))
async def removetutorial(bot, message):
    userid = message.from_user.id if message.from_user else None
    if not userid:
        return await message.reply("<b>🕵️ Anonymous admin</b>\n\n<blockquote>Turn off anonymous admin, then send this command again.</blockquote>")
    chat_type = message.chat.type
    if chat_type == enums.ChatType.PRIVATE:
        return await message.reply_text("<b>👥 Groups only</b>\n\n<blockquote>Try this command in your own group.</blockquote>")
    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grpid = message.chat.id
    else:
        return
    userid = message.from_user.id
    user = await bot.get_chat_member(grpid, userid)
    if user.status != enums.ChatMemberStatus.ADMINISTRATOR and user.status != enums.ChatMemberStatus.OWNER and userid not in ADMINS:
        return
    else:
        pass
    reply = await message.reply_text("<b>⏳ Please wait…</b>")
    await save_group_settings(grpid, 'tutorial', "")
    await save_group_settings(grpid, 'is_tutorial', False)
    await reply.edit_text("<b>🗑 Tutorial removed</b>")

@Client.on_message(filters.command("restart") & filters.user(ADMINS))
async def stop_button(bot, message):
    msg = await bot.send_message(text="**🔄 𝙿𝚁𝙾𝙲𝙴𝚂𝚂𝙴𝚂 𝚂𝚃𝙾𝙿𝙴𝙳. 𝙱𝙾𝚃 𝙸𝚂 𝚁𝙴𝚂𝚃𝙰𝚁𝚃𝙸𝙽𝙶...**", chat_id=message.chat.id)       
    await asyncio.sleep(3)
    await msg.edit("**✅️ 𝙱𝙾𝚃 𝙸𝚂 𝚁𝙴𝚂𝚃𝙰𝚁𝚃𝙴𝙳. 𝙽𝙾𝚆 𝚈𝙾𝚄 𝙲𝙰𝙽 𝚄𝚂𝙴 𝙼𝙴**")
    os.execl(sys.executable, sys.executable, *sys.argv)

@Client.on_message(filters.command("nofsub"))
async def nofsub(client, message):
    userid = message.from_user.id if message.from_user else None
    if not userid:
        return await message.reply("<b>🕵️ Anonymous admin</b>\n\n<blockquote>Turn off anonymous admin, then send this command again.</blockquote>")
    chat_type = message.chat.type
    if chat_type == enums.ChatType.PRIVATE:
        return await message.reply_text("<b>👥 Groups only</b>\n\n<blockquote>Try this command in your own group.</blockquote>")
    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grpid = message.chat.id
        title = message.chat.title
    else:
        return
    userid = message.from_user.id
    user = await client.get_chat_member(grpid, userid)
    if user.status != enums.ChatMemberStatus.ADMINISTRATOR and user.status != enums.ChatMemberStatus.OWNER and userid not in ADMINS:
        return
    else:
        pass
    await save_group_settings(grpid, 'fsub', None)
    await message.reply_text(f"<b>Successfully removed force subscribe from {title}.</b>")

@Client.on_message(filters.command('fsub'))
async def fsub(client, message):
    userid = message.from_user.id if message.from_user else None
    if not userid:
        return await message.reply("<b>🕵️ Anonymous admin</b>\n\n<blockquote>Turn off anonymous admin, then send this command again.</blockquote>")
    chat_type = message.chat.type
    if chat_type == enums.ChatType.PRIVATE:
        return await message.reply_text("<b>👥 Groups only</b>\n\n<blockquote>Try this command in your own group.</blockquote>")
    elif chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grpid = message.chat.id
        title = message.chat.title
    else:
        return
    userid = message.from_user.id
    user = await client.get_chat_member(grpid, userid)
    if user.status != enums.ChatMemberStatus.ADMINISTRATOR and user.status != enums.ChatMemberStatus.OWNER and userid not in ADMINS:
        return
    else:
        pass
    try:
        ids = message.text.split(" ", 1)[1]
        fsub_ids = [int(id) for id in ids.split()]
    except IndexError:
        return await message.reply_text("<b>Command Incomplete!\n\nAdd Multiple Channel By Seperate Space. Like: /fsub id1 id2 id3</b>")
    except ValueError:
        return await message.reply_text('<b>Make Sure Ids are Integer.</b>')        
    channels = "Channels:\n"
    for id in fsub_ids:
        try:
            chat = await client.get_chat(id)
        except Exception as e:
            return await message.reply_text(f"<b>{id} is invalid!\nMake sure this bot admin in that channel.\n\nError - {e}</b>")
        if chat.type != enums.ChatType.CHANNEL:
            return await message.reply_text(f"<b>{id} is not channel.</b>")
        channels += f'{chat.title}\n'
    await save_group_settings(grpid, 'fsub', fsub_ids)
    await message.reply_text(f"<b>Successfully set force channels for {title} to\n\n{channels}\n\nYou can remove it by /nofsub.</b>")
        

@Client.on_message(filters.command("add_premium"))
async def give_premium_cmd_handler(client, message):
    if not (PREMIUM_MODE or REFERRAL_MODE):
        return 
    user_id = message.from_user.id
    if user_id not in ADMINS:
        await message.delete()
        return
    if len(message.command) == 3:
        if not message.command[1].isdigit():
            return await message.reply_text("The user id must be a number.")
        user_id = int(message.command[1])  # Convert the user_id to integer
        time = message.command[2]        
        seconds = await get_seconds(time)
        if seconds > 0:
            expiry_time = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
            user_data = {"id": user_id, "expiry_time": expiry_time} 
            await db.update_user(user_data)  # Use the update_user method to update or insert user data
            await message.reply_text("Premium access added to the user.")            
            await client.send_message(
                chat_id=user_id,
                text=f"<b>ᴘʀᴇᴍɪᴜᴍ ᴀᴅᴅᴇᴅ ᴛᴏ ʏᴏᴜʀ ᴀᴄᴄᴏᴜɴᴛ ꜰᴏʀ {time} ᴇɴᴊᴏʏ 😀\n</b>",                
            )
        else:
            await message.reply_text("Invalid time format. Please use '1day for days', '1hour for hours', or '1min for minutes', or '1month for months' or '1year for year'")
    else:
        await message.reply_text("<b>Usage: /add_premium user_id time \n\nExample /add_premium 1252789 10day \n\n(e.g. for time units '1day for days', '1hour for hours', or '1min for minutes', or '1month for months' or '1year for year')</b>")
        
@Client.on_message(filters.command("remove_premium"))
async def remove_premium_cmd_handler(client, message):
    if not (PREMIUM_MODE or REFERRAL_MODE):
        return 
    user_id = message.from_user.id
    if user_id not in ADMINS:
        await message.delete()
        return
    if len(message.command) == 2:
        if not message.command[1].isdigit():
            return await message.reply_text("The user id must be a number.")
        user_id = int(message.command[1])  # Convert the user_id to integer
        time = "1s"
        seconds = await get_seconds(time)
        if seconds > 0:
            expiry_time = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
            user_data = {"id": user_id, "expiry_time": expiry_time}  # Using "id" instead of "user_id"
            await db.update_user(user_data)  # Use the update_user method to update or insert user data
            await message.reply_text("Premium access removed to the user.")
            await client.send_message(
                chat_id=user_id,
                text="<b>premium removed by admins \n\n Contact Admin if this is mistake \n\n 👮 Admin : {} \n</b>".format(OWNER_LNK),                
            )
        else:
            await message.reply_text("Invalid time format.'")
    else:
        await message.reply_text("Usage: /remove_premium user_id")
        
@Client.on_message(filters.command("plan"))
async def plans_cmd_handler(client, message):
    if not PREMIUM_MODE:
        return
    btn = [[InlineKeyboardButton("🧾 Send payment receipt", url=OWNER_LNK)],
           [InlineKeyboardButton("✖️ Close", callback_data="close_data")]]
    await message.reply_photo(photo=PAYMENT_QR, caption=PAYMENT_TEXT, reply_markup=InlineKeyboardMarkup(btn))


@Client.on_message(filters.command("refer") & filters.private)
async def refer_cmd(client, message):
    if not REFERRAL_MODE:
        return
    text, rows = await referral_page(message.from_user.id)
    rows.append([InlineKeyboardButton("✖️ Close", callback_data="close_data")])
    await message.reply_text(text, reply_markup=InlineKeyboardMarkup(rows), link_preview_options=NO_PREVIEW)


@Client.on_message(filters.command("myplan"))
async def check_plans_cmd(client, message):
    if not (PREMIUM_MODE or REFERRAL_MODE):
        return
    user_id = message.from_user.id
    close = [InlineKeyboardButton("✖️ Close", callback_data="close_data")]
    if await db.has_premium_access(user_id):
        left = await db.check_remaining_uasge(user_id)
        expiry = (datetime.datetime.now() + left).strftime("%d %b %Y, %H:%M")
        text = script.MYPLAN_TXT.format(left=readable_time(left.total_seconds()), expiry=expiry)
        return await message.reply_text(text, reply_markup=InlineKeyboardMarkup([close]))
    rows = plan_rows()
    if PREMIUM_MODE:
        rows.insert(0, [InlineKeyboardButton("⚡ Free 5-minute trial", callback_data="get_trail")])
    await message.reply_text(script.NOPLAN_TXT, reply_markup=InlineKeyboardMarkup(rows + [close]))

@Client.on_message(filters.command("totalrequests") & filters.private & filters.user(ADMINS))
async def total_requests(client, message):
    if join_db().isActive():
        total = await join_db().get_all_users_count()
        await message.reply_text(
            text=f"Total Requests: {total}",
            parse_mode=enums.ParseMode.MARKDOWN,
            link_preview_options=NO_PREVIEW
        )

@Client.on_message(filters.command("purgerequests") & filters.private & filters.user(ADMINS))
async def purge_requests(client, message):   
    if join_db().isActive():
        await join_db().delete_all_users()
        await message.reply_text(
            text="Purged All Requests.",
            parse_mode=enums.ParseMode.MARKDOWN,
            link_preview_options=NO_PREVIEW
        )


