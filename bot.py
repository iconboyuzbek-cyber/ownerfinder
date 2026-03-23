"""
============================================================
  Kanal Yaratuvchisini Topuvchi Telegram Bot
  - Public kanal  : Bot API orqali
  - Private kanal : Telethon (userbot) orqali
============================================================
  O'rnatish: pip install python-telegram-bot telethon
  Ishga tushirish: python bot.py
============================================================
"""

import logging
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, filters, ContextTypes
)

# Telethon
from telethon import TelegramClient
from telethon.tl.functions.channels import GetParticipantsRequest
from telethon.tl.types import (
    ChannelParticipantsAdmins,
    ChannelParticipantCreator,
)
from telethon.errors import (
    ChatAdminRequiredError,
    ChannelPrivateError,
    UsernameNotOccupiedError,
    FloodWaitError,
)

# ============================================================
#   SOZLAMALAR — bularni to'ldiring!
# ============================================================

BOT_TOKEN  = "SIZNING_BOT_TOKENINGIZ"   # @BotFather dan
API_ID     = 0                           # my.telegram.org dan (int)
API_HASH   = "SIZNING_API_HASHINGIZ"    # my.telegram.org dan
SESSION    = "userbot_session"           # sessiya fayli nomi (.session)

# ============================================================

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Telethon clienti (global)
tg_client: TelegramClient = None


# ─────────────────────────────────────────
#   YORDAMCHI FUNKSIYALAR
# ─────────────────────────────────────────

def clean_username(text: str) -> str:
    """Matndan Telegram username yoki kanal ID ni ajratib oladi."""
    text = text.strip()
    for prefix in ["https://t.me/", "http://t.me/", "t.me/"]:
        if text.startswith(prefix):
            text = text[len(prefix):]
    text = text.split("/")[0].strip()
    if text.lstrip("-").isdigit():
        return text  # Raqamli ID
    if not text.startswith("@"):
        text = "@" + text
    return text


def user_link(user) -> str:
    """Foydalanuvchi uchun Telegram havolasi."""
    if hasattr(user, "username") and user.username:
        return f"https://t.me/{user.username}"
    return "Yo'q"


# ─────────────────────────────────────────
#   TELETHON ORQALI QIDIRISH
# ─────────────────────────────────────────

async def find_via_telethon(target: str) -> dict:
    """
    Telethon (userbot) orqali kanal/guruh yaratuvchisini topadi.
    Public, private (a'zo bo'lsangiz) kanallarda ishlaydi.
    """
    global tg_client
    result = {"ok": False, "error": None, "creator": None, "chat": None}

    if not tg_client or not tg_client.is_connected():
        result["error"] = "Telethon ulangan emas. /start dan qayta urinib ko'ring."
        return result

    try:
        # Kanal ma'lumotlari
        entity = await tg_client.get_entity(target)
        result["chat"] = entity

        # Admin ro'yxati
        participants = await tg_client(GetParticipantsRequest(
            channel=entity,
            filter=ChannelParticipantsAdmins(),
            offset=0,
            limit=200,
            hash=0
        ))

        for p in participants.participants:
            if isinstance(p, ChannelParticipantCreator):
                # Bu yaratuvchi — user ma'lumotini topamiz
                for user in participants.users:
                    if user.id == p.user_id:
                        result["creator"] = user
                        result["ok"] = True
                        return result

        # Yaratuvchi ro'yxatda ko'rinmagan (yashirgan)
        result["ok"] = True
        result["creator"] = None
        return result

    except ChannelPrivateError:
        result["error"] = "🔒 Bu kanal yopiq va siz a'zo emassiz."
    except ChatAdminRequiredError:
        result["error"] = "🚫 Adminlar ro'yxatini ko'rish uchun ruxsat yo'q."
    except UsernameNotOccupiedError:
        result["error"] = "❌ Bunday username topilmadi."
    except FloodWaitError as e:
        result["error"] = f"⏳ Telegram cheklovi: {e.seconds} soniya kutish kerak."
    except ValueError as e:
        result["error"] = f"❌ Noto'g'ri username yoki ID: {e}"
    except Exception as e:
        result["error"] = f"❌ Kutilmagan xatolik: {type(e).__name__}: {e}"

    return result


# ─────────────────────────────────────────
#   BOT HANDLERLARI
# ─────────────────────────────────────────

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "👋 <b>Kanal Yaratuvchisi Toppuvchi Bot</b>\n\n"
        "Men Telegram kanal yoki guruh yaratuvchisini aniqlayman.\n\n"
        "📌 <b>Qanday ishlatish:</b>\n"
        "Kanal username yoki havolasini yuboring:\n"
        "• <code>@kanalname</code>\n"
        "• <code>https://t.me/kanalname</code>\n"
        "• <code>-1001234567890</code> (kanal ID)\n\n"
        "🔍 <b>Imkoniyatlar:</b>\n"
        "✅ Ochiq (public) kanallar\n"
        "✅ Yopiq kanallar (a'zo bo'lsangiz)\n"
        "⚠️ Yaratuvchi yashirgan bo'lsa — aniqlanmaydi\n\n"
        "/help — Yordam\n"
        "/status — Bot holati"
    )
    await update.message.reply_text(text, parse_mode="HTML")


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "📖 <b>Yordam</b>\n\n"
        "<b>Buyruqlar:</b>\n"
        "/start — Bosh menyu\n"
        "/status — Telethon ulanganligini tekshirish\n"
        "/help — Ushbu yordam\n\n"
        "<b>Qidirish:</b>\n"
        "Shunchaki kanal username'ini yuboring.\n\n"
        "<b>Cheklovlar:</b>\n"
        "• Siz a'zo bo'lmagan yopiq kanallar — ko'rinmaydi\n"
        "• Yaratuvchi adminlikni yashirsa — aniqlanmaydi\n"
        "• Flood limit: bir daqiqada 5-10 ta so'rov\n\n"
        "<b>Misol:</b>\n"
        "<code>@durov</code>"
    )
    await update.message.reply_text(text, parse_mode="HTML")


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global tg_client
    if tg_client and tg_client.is_connected():
        me = await tg_client.get_me()
        status = (
            f"✅ <b>Telethon ulangan</b>\n"
            f"👤 Akkaunt: {me.first_name} "
            f"({'@' + me.username if me.username else me.id})"
        )
    else:
        status = "❌ <b>Telethon ulanmagan</b>\nBotni qayta ishga tushiring."
    await update.message.reply_text(status, parse_mode="HTML")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Asosiy handler — kanal qidiruvi."""
    text = update.message.text.strip()
    if not text:
        return

    target = clean_username(text)
    msg = await update.message.reply_text(
        f"🔍 <b>{target}</b> qidirilmoqda...", parse_mode="HTML"
    )

    # Telethon orqali qidirish
    res = await find_via_telethon(target)

    if not res["ok"]:
        await msg.edit_text(
            f"⚠️ <b>Xatolik:</b>\n{res['error']}",
            parse_mode="HTML"
        )
        return

    chat = res["chat"]
    creator = res["creator"]

    # Kanal nomi
    chat_title = getattr(chat, "title", None) or getattr(chat, "first_name", "Noma'lum")
    chat_id = chat.id
    chat_username = getattr(chat, "username", None)
    chat_link = f"https://t.me/{chat_username}" if chat_username else "Yopiq kanal"

    if creator:
        c_name = f"{getattr(creator, 'first_name', '') or ''} {getattr(creator, 'last_name', '') or ''}".strip()
        c_username = f"@{creator.username}" if creator.username else "Yo'q"
        c_id = creator.id
        c_link = user_link(creator)
        c_bot = "🤖 Bot" if creator.bot else "👤 Foydalanuvchi"
        c_verified = "✅ Tasdiqlangan" if getattr(creator, "verified", False) else ""

        response = (
            f"✅ <b>Yaratuvchi topildi!</b>\n\n"
            f"📢 <b>Kanal:</b> {chat_title}\n"
            f"🔗 <b>Kanal havolasi:</b> {chat_link}\n"
            f"🆔 <b>Kanal ID:</b> <code>{chat_id}</code>\n\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 <b>Yaratuvchi:</b> {c_name}\n"
            f"🔗 <b>Username:</b> {c_username}\n"
            f"🆔 <b>User ID:</b> <code>{c_id}</code>\n"
            f"🏷️ <b>Turi:</b> {c_bot} {c_verified}\n"
            f"📎 <b>Profil:</b> {c_link}"
        )
    else:
        response = (
            f"⚠️ <b>Yaratuvchi aniqlanmadi</b>\n\n"
            f"📢 <b>Kanal:</b> {chat_title}\n"
            f"🔗 <b>Kanal havolasi:</b> {chat_link}\n"
            f"🆔 <b>Kanal ID:</b> <code>{chat_id}</code>\n\n"
            f"ℹ️ Yaratuvchi o'zini adminlar ro'yxatidan yashirgan."
        )

    # Inline tugma — profilga o'tish
    keyboard = None
    if creator and creator.username:
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("👤 Profilga o'tish", url=f"https://t.me/{creator.username}")]
        ])

    await msg.edit_text(response, parse_mode="HTML", reply_markup=keyboard)


# ─────────────────────────────────────────
#   ISHGA TUSHIRISH
# ─────────────────────────────────────────

async def main():
    global tg_client

    # Telethon clientini ishga tushirish
    logger.info("Telethon ishga tushirilmoqda...")
    tg_client = TelegramClient(SESSION, API_ID, API_HASH)
    await tg_client.start()
    me = await tg_client.get_me()
    logger.info(f"Telethon ulandi: {me.first_name} (@{me.username})")

    # Telegram bot
    logger.info("Bot ishga tushirilmoqda...")
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("✅ Bot tayyor!")

    # Ikkalasini parallel ishga tushirish
    async with app:
        await app.start()
        await app.updater.start_polling()
        await tg_client.run_until_disconnected()
        await app.updater.stop()
        await app.stop()


if __name__ == "__main__":
    asyncio.run(main())
