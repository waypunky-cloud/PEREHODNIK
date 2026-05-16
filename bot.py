import logging
import json
import os
from datetime import datetime, date
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

# ─── Настройки ───────────────────────────────────────────────
BOT_TOKEN  = os.getenv("BOT_TOKEN")
GROUP_LINK = "https://t.me/KrustyCard"
GROUP_NAME = "𝐊𝐫𝐮𝐬𝐭𝐲𝐂𝐚𝐫𝐝 ► скʏпкᴀ кᴀᴘт по пмᴘ и молдовᴇ"
ADMIN_ID   = 8673511677

WELCOME_TEXT = (
    "👋 Рады тебя видеть!\n\n"
    "Нажми кнопку ниже, чтобы вступить в нашу группу 👇"
)

WELCOME_IMAGE = "welcome.jpg"
COUNTER_FILE  = "counter.json"
# ─────────────────────────────────────────────────────────────

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)


# ── Счётчик ──────────────────────────────────────────────────

def load_data() -> dict:
    if os.path.exists(COUNTER_FILE):
        with open(COUNTER_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"total": 0, "users": {}, "daily": {}}


def save_data(data: dict) -> None:
    with open(COUNTER_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def record_visit(user) -> tuple[dict, bool]:
    """Записывает визит. Возвращает (data, is_repeat)."""
    data    = load_data()
    user_id = str(user.id)
    is_repeat = user_id in data["users"]

    today = date.today().isoformat()

    if not is_repeat:
        data["total"] += 1
        data["daily"][today] = data["daily"].get(today, 0) + 1
        data["users"][user_id] = {
            "name":     user.full_name,
            "username": user.username or "",
            "date":     today,
            "time":     datetime.now().strftime("%H:%M"),
        }
        save_data(data)

    return data, is_repeat


# ── Хэндлеры ─────────────────────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    data, is_repeat = record_visit(user)

    keyboard = [[InlineKeyboardButton(f"➡️ {GROUP_NAME}", url=GROUP_LINK)]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if os.path.exists(WELCOME_IMAGE):
        with open(WELCOME_IMAGE, "rb") as photo:
            await update.message.reply_photo(
                photo=photo,
                caption=WELCOME_TEXT,
                reply_markup=reply_markup,
            )
    else:
        await update.message.reply_text(WELCOME_TEXT, reply_markup=reply_markup)

    # Уведомление админу только при первом визите
    if not is_repeat:
        total  = data["total"]
        unique = len(data["users"])
        try:
            await context.bot.send_message(
                chat_id=ADMIN_ID,
                text=(
                    f"👤 Новый пользователь!\n"
                    f"{user.full_name} (@{user.username or '—'})\n"
                    f"🔢 Всего: {total} | 👥 Уникальных: {unique}"
                ),
            )
        except Exception:
            pass


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Нет доступа.")
        return

    data  = load_data()
    total = data["total"]
    unique = len(data["users"])
    daily = data.get("daily", {})

    today_str     = date.today().isoformat()
    yesterday_str = date.fromordinal(date.today().toordinal() - 1).isoformat()
    today_count     = daily.get(today_str, 0)
    yesterday_count = daily.get(yesterday_str, 0)

    best_day, best_count = max(daily.items(), key=lambda x: x[1]) if daily else ("—", 0)

    sorted_days = sorted(daily.items(), key=lambda x: x[0], reverse=True)[:7]
    chart_lines = []
    for day, count in sorted_days:
        bar = "█" * min(count, 20) + (f" +{count - 20}" if count > 20 else "")
        chart_lines.append(f"`{day}`  {bar} {count}")
    chart = "\n".join(chart_lines) or "Нет данных"

    await update.message.reply_text(
        f"📊 *Статистика*\n"
        f"{'─' * 28}\n"
        f"👥 Уникальных пользователей: `{unique}`\n\n"
        f"📅 Сегодня: `{today_count}`\n"
        f"📅 Вчера: `{yesterday_count}`\n"
        f"🏆 Лучший день: `{best_day}` — `{best_count}`\n\n"
        f"*График (последние 7 дней):*\n"
        f"{chart}",
        parse_mode="Markdown",
    )


# ── Запуск ───────────────────────────────────────────────────

def main() -> None:
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stats", stats))

    print("✅ Бот запущен. Нажмите Ctrl+C для остановки.")
    app.run_polling()


if __name__ == "__main__":
    main()
