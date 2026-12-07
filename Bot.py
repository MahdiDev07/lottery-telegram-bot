# import asyncio
# import json
# import os
# import secrets
# from datetime import datetime, timezone
# from pathlib import Path

# from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# import threading

# from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
# from telegram.constants import ChatMemberStatus
# from telegram.error import TelegramError
# from telegram.ext import (
#     Application,
#     CallbackQueryHandler,
#     ChatMemberHandler,
#     CommandHandler,
#     ContextTypes,
# )

# import logging

# logging.basicConfig(
#     format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
#     level=logging.INFO,
# )
# logger = logging.getLogger(__name__)

# BOT_TOKEN = "8993519363:AAGmpfnAtGR36eFR-Ki4pkTUD6KNf3MSMdc"
# CHANNEL_ID = "@beautyplus_jolfa"  # یا شناسه عددی مثل -1001234567890
# CHANNEL_URL = "https://t.me/beautyplus_jolfa"
# ADMIN_CHAT_ID_RAW = os.environ.get("ADMIN_CHAT_ID", "").strip() #ADMIN chat id
# ADMIN_CHAT_ID: int | None = int(ADMIN_CHAT_ID_RAW) if ADMIN_CHAT_ID_RAW.lstrip("-").isdigit() else None

# STARTERS_DATA_FILE = Path("starters.json")
# ALL_DATA_FILE = Path("participants.json")
# ACTIVE_DATA_FILE = Path("active_participants.json")

# ACTIVE_STATUSES = {
#     ChatMemberStatus.MEMBER,
#     ChatMemberStatus.ADMINISTRATOR,
#     ChatMemberStatus.OWNER,
# }
# LEFT_STATUSES = {
#     ChatMemberStatus.LEFT,
#     ChatMemberStatus.BANNED,
# }

# CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
# CODE_LENGTH = 6
# RLM = "\u200f"
# file_lock = asyncio.Lock()


# def now_utc_str() -> str:
#     return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


# def write_active_snapshot(all_records: list[dict]) -> None:
#     active_only = [item for item in all_records if item.get("active") is True]
#     ACTIVE_DATA_FILE.write_text(
#         json.dumps(active_only, ensure_ascii=False, indent=2),
#         encoding="utf-8",
#     )


# def load_json_list(path: Path) -> list[dict]:
#     if not path.exists():
#         path.write_text("[]", encoding="utf-8")
#         return []
#     try:
#         data = json.loads(path.read_text(encoding="utf-8"))
#         return data if isinstance(data, list) else []
#     except json.JSONDecodeError:
#         return []


# def load_participants(path: Path) -> list[dict]:
#     records = load_json_list(path)
#     used_codes: set[str] = {
#         str(item.get("lottery_code", "")).strip()
#         for item in records
#         if isinstance(item, dict) and str(item.get("lottery_code", "")).strip()
#     }

#     for item in records:
#         if isinstance(item, dict):
#             if "active" not in item:
#                 item["active"] = True
#             if not str(item.get("lottery_code", "")).strip():
#                 new_code = generate_unique_code(used_codes)
#                 item["lottery_code"] = new_code
#                 used_codes.add(new_code)

#     write_active_snapshot(records)
#     return records


# def generate_unique_code(existing_codes: set[str]) -> str:
#     while True:
#         code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
#         if code not in existing_codes:
#             return code


# starters: list[dict] = load_json_list(STARTERS_DATA_FILE)
# participants: list[dict] = load_participants(ALL_DATA_FILE)


# def find_record_by_user_id(records: list[dict], user_id: int) -> dict | None:
#     for item in records:
#         if isinstance(item, dict) and str(item.get("user_id", "")) == str(user_id):
#             return item
#     return None


# async def log_starter(user_id: int, username: str | None, full_name: str) -> None:
#     """هر کاربری که ربات را استارت کند (حتی بدون عضویت در کانال) در starters.json ثبت می‌شود."""
#     timestamp = now_utc_str()
#     formatted_username = f"@{username}" if username else ""

#     async with file_lock:
#         existing = find_record_by_user_id(starters, user_id)
#         if existing is not None:
#             existing["username"] = formatted_username
#             existing["full_name"] = full_name
#             existing["last_started_at"] = timestamp
#             existing["start_count"] = int(existing.get("start_count", 1)) + 1
#         else:
#             starters.append({
#                 "user_id": user_id,
#                 "username": formatted_username,
#                 "full_name": full_name,
#                 "first_started_at": timestamp,
#                 "last_started_at": timestamp,
#                 "start_count": 1,
#             })

#         STARTERS_DATA_FILE.write_text(
#             json.dumps(starters, ensure_ascii=False, indent=2),
#             encoding="utf-8",
#         )


# async def save_or_reactivate_participant(
#     user_id: int, username: str | None, full_name: str
# ) -> tuple[str, str]:
#     timestamp = now_utc_str()
#     formatted_username = f"@{username}" if username else ""

#     async with file_lock:
#         used_codes: set[str] = {
#             str(item.get("lottery_code", "")).strip()
#             for item in participants
#             if isinstance(item, dict) and str(item.get("lottery_code", "")).strip()
#         }

#         existing = find_record_by_user_id(participants, user_id)
#         if existing is not None:
#             existing["username"] = formatted_username
#             existing["full_name"] = full_name

#             code = str(existing.get("lottery_code", "")).strip()
#             if not code:
#                 code = generate_unique_code(used_codes)
#                 existing["lottery_code"] = code

#             if existing.get("active") is True:
#                 status_result = "already_active"
#             else:
#                 existing["active"] = True
#                 existing["reactivated_at"] = timestamp
#                 existing.pop("left_at", None)
#                 status_result = "reactivated"
#         else:
#             code = generate_unique_code(used_codes)
#             participants.append({
#                 "user_id": user_id,
#                 "username": formatted_username,
#                 "full_name": full_name,
#                 "lottery_code": code,
#                 "active": True,
#                 "joined_at": timestamp,
#             })
#             status_result = "created"

#         ALL_DATA_FILE.write_text(
#             json.dumps(participants, ensure_ascii=False, indent=2),
#             encoding="utf-8",
#         )
#         write_active_snapshot(participants)
#         return status_result, code


# async def deactivate_participant(user_id: int) -> bool:
#     timestamp = now_utc_str()
#     async with file_lock:
#         existing = find_record_by_user_id(participants, user_id)
#         if existing is None or existing.get("active") is False:
#             return False

#         existing["active"] = False
#         existing["left_at"] = timestamp

#         ALL_DATA_FILE.write_text(
#             json.dumps(participants, ensure_ascii=False, indent=2),
#             encoding="utf-8",
#         )
#         write_active_snapshot(participants)
#         return True


# async def is_user_member(context: ContextTypes.DEFAULT_TYPE, user_id: int) -> bool:
#     try:
#         member = await context.bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
#         return member.status in ACTIVE_STATUSES
#     except TelegramError:
#         return False


# def membership_keyboard() -> InlineKeyboardMarkup:
#     return InlineKeyboardMarkup([
#         [InlineKeyboardButton("عضویت در کانال", url=CHANNEL_URL)],
#         [InlineKeyboardButton("عضو شدم✅", callback_data="check_membership")],
#     ])


# async def send_reply(update: Update, text: str, from_callback: bool) -> None:
#     if from_callback and update.callback_query and update.callback_query.message:
#         try:
#             await update.callback_query.message.delete()
#         except TelegramError:
#             pass
#         await update.callback_query.message.reply_text(text=text)
#     elif update.message:
#         await update.message.reply_text(text=text)


# async def send_json_backups(bot, caption_prefix: str = "بکاپ خودکار") -> int:
#     if not ADMIN_CHAT_ID:
#         logger.warning("ADMIN_CHAT_ID تنظیم نشده است؛ بکاپ ارسال نشد.")
#         return 0

#     stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
#     sent_count = 0

#     for path in (STARTERS_DATA_FILE, ALL_DATA_FILE, ACTIVE_DATA_FILE):
#         if not path.exists():
#             logger.warning("فایل بکاپ وجود ندارد: %s", path)
#             continue

#         try:
#             with path.open("rb") as f:
#                 await bot.send_document(
#                     chat_id=ADMIN_CHAT_ID,
#                     document=f,
#                     filename=path.name,
#                     caption=f"{caption_prefix} — {path.name}\n{stamp}",
#                 )
#             sent_count += 1
#         except TelegramError as exc:
#             logger.error("خطای تلگرام در ارسال فایل %s به %s: %s", path.name, ADMIN_CHAT_ID, exc)

#     return sent_count


# async def register_user(update: Update, from_callback: bool = False) -> None:
#     user = update.effective_user
#     if not user:
#         return

#     full_name = user.full_name or "کاربر"
#     result, code = await save_or_reactivate_participant(
#         user_id=user.id,
#         username=user.username,
#         full_name=full_name,
#     )

#     if result == "already_active":
#         header = f"{RLM}{full_name} عزیز،\nشما قبلاً در قرعه‌کشی ثبت‌نام کرده‌اید."
#     elif result == "reactivated":
#         header = f"{RLM}{full_name} عزیز،\nعضویت شما دوباره تایید و ثبت‌نامتان در قرعه‌کشی فعال شد."
#     else:
#         header = f"{RLM}{full_name} عزیز،\nثبت‌نام شما در قرعه‌کشی با موفقیت تایید و ثبت شد."

#     msg = (
#         f"{header}\n"
#         f"کد قرعه‌کشی شما: {code}\n"
#         f"این کد را تا آخرین لحظه قرعه‌کشی نگه دارین."
#     )

#     await send_reply(update, msg, from_callback=from_callback)
#     await send_json_backups(update.get_bot(), caption_prefix="ثبت‌نام/فعال‌سازی جدید")


# async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
#     user = update.effective_user
#     if not user or not update.message:
#         return

#     full_name = user.full_name or "کاربر"
#     await log_starter(user_id=user.id, username=user.username, full_name=full_name)

#     if await is_user_member(context, user.id):
#         await register_user(update, from_callback=False)
#     else:
#         await update.message.reply_text(
#             text="برای شرکت در قرعه‌کشی ابتدا در کانال عضو شوید و سپس روی «عضو شدم» کلیک کنید.",
#             reply_markup=membership_keyboard(),
#         )


# async def handle_check_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
#     query = update.callback_query
#     user = update.effective_user
#     if not query or not user:
#         return

#     if await is_user_member(context, user.id):
#         await query.answer("عضویت شما تایید شد.")
#         await register_user(update, from_callback=True)
#     else:
#         await query.answer(
#             text="هنوز عضو کانال نشده‌اید. ابتدا عضو شوید و سپس «عضو شدم» را بزنید.",
#             show_alert=True,
#         )


# async def handle_channel_member_update(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
#     chat_member = update.chat_member
#     if not chat_member:
#         return

#     channel_match = (
#         str(chat_member.chat.id) == str(CHANNEL_ID)
#         or (chat_member.chat.username and f"@{chat_member.chat.username}".lower() == str(CHANNEL_ID).lower())
#     )
#     if not channel_match:
#         return

#     old_status = chat_member.old_chat_member.status
#     new_status = chat_member.new_chat_member.status
#     target_user = chat_member.new_chat_member.user

#     was_active = old_status in ACTIVE_STATUSES
#     now_left = new_status in LEFT_STATUSES

#     if was_active and now_left:
#         deactivated = await deactivate_participant(target_user.id)
#         if deactivated:
#             full_name = target_user.full_name or "کاربر"
#             left_message = (
#                 f"{RLM}{full_name} عزیز،\n"
#                 f"شما به علت خارج شدن از کانال از قرعه‌کشی حذف شدین.\n"
#                 f"اگه می‌خواین دوباره توی قرعه‌کشی ثبت‌نام کنین، وارد کانال بشین و روی «عضو شدم» کلیک کنین."
#             )
#             try:
#                 await context.bot.send_message(
#                     chat_id=target_user.id,
#                     text=left_message,
#                     reply_markup=membership_keyboard(),
#                 )
#             except TelegramError:
#                 pass
#             await send_json_backups(context.bot, caption_prefix="خروج کاربر از کانال")


# async def backup_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
#     user = update.effective_user
#     if not user or not update.message:
#         return
#     if ADMIN_CHAT_ID is not None and user.id != ADMIN_CHAT_ID:
#         return

#     sent_count = await send_json_backups(context.bot, caption_prefix="بکاپ دستی")
#     if sent_count > 0:
#         await update.message.reply_text(f"{sent_count} فایل بکاپ ارسال شد.")
#     else:
#         await update.message.reply_text(
#             "هیچ فایل بکاپی ارسال نشد. ممکن است فایل‌های JSON هنوز ساخته نشده باشند یا خطایی رخ داده باشد؛ Logs را بررسی کنید."
#         )


# def start_health_server() -> None:
#     port = int(os.environ.get("PORT", "10000"))

#     class HealthHandler(BaseHTTPRequestHandler):
#         def do_GET(self) -> None:
#             self.send_response(200)
#             self.send_header("Content-type", "text/plain; charset=utf-8")
#             self.end_headers()
#             self.wfile.write(b"OK")

#         def do_HEAD(self) -> None:
#             self.send_response(200)
#             self.end_headers()

#         def log_message(self, format: str, *args) -> None:
#             return

#     server = ThreadingHTTPServer(("0.0.0.0", port), HealthHandler)
#     thread = threading.Thread(target=server.serve_forever, daemon=True)
#     thread.start()


# async def error_handler(update: object, context) -> None:
#     logger.error("Exception while handling an update:", exc_info=context.error)


# def main() -> None:
#     app = Application.builder().token(BOT_TOKEN).read_timeout(30.0).write_timeout(30.0).connect_timeout(30.0).build()

#     app.add_handler(CommandHandler("start", start))
#     app.add_handler(CallbackQueryHandler(handle_check_callback, pattern="^check_membership$"))
#     app.add_handler(ChatMemberHandler(handle_channel_member_update, ChatMemberHandler.CHAT_MEMBER))
#     app.add_handler(CommandHandler("backup", backup_command))
#     app.add_error_handler(error_handler)
#     start_health_server()

#     app.run_polling(allowed_updates=Update.ALL_TYPES)


# if __name__ == "__main__":
#     main()
