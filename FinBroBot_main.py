
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler, filters,
    ContextTypes, CallbackQueryHandler
)
from replit import db
from datetime import datetime, timedelta
from collections import defaultdict
import json
import csv
import os

TOKEN = "7214584388:AAE1SH4Qhr9ye2KKezHFwHSCZTBAwWSIb_c"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Привет! Я FinBroBot 💼
"
        "Я помогу тебе вести финансы, ставить цели, получать советы и даже делиться бюджетом с семьёй.

"
        "📌 Команды:
"
        "/balance — текущий баланс
"
        "/history — история операций
"
        "/stats — статистика по дням
"
        "/stats_by_category — статистика по категориям
"
        "/export — экспорт в CSV
"
        "/add_goal — добавить цель
"
        "/goals — список целей
"
        "/family_stats — семейный бюджет
"
        "/advice — совет по тратам
"
        "/help — список команд"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.message.from_user.id)
    text = update.message.text.strip()

    try:
        sign = text[0]
        parts = text[1:].split(maxsplit=1)
        amount = int(parts[0])
        category = parts[1] if len(parts) > 1 else "Без категории"
        now = datetime.now()
        date_str = now.strftime("%d.%m %H:%M")
        day_key = now.strftime("%Y-%m-%d")

        user_data = db.get(user_id, {"balance": 0, "history": [], "goals": []})
        if sign == "+":
            user_data["balance"] += amount
        elif sign == "-":
            amount = -amount
            user_data["balance"] += amount
        else:
            await update.message.reply_text("Используй формат +100 еда или -200 кафе")
            return

        user_data["history"].append({
            "amount": amount,
            "category": category.lower(),
            "date": date_str,
            "day": day_key
        })
        db[user_id] = user_data

        await update.message.reply_text(f"✅ Учтено: {'+' if amount > 0 else ''}{amount} ₽ ({category})")

    except Exception as e:
        await update.message.reply_text("❗ Ошибка. Используй формат: +500 еда или -200 кафе")

async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.message.from_user.id)
    data = db.get(user_id, {"balance": 0})
    await update.message.reply_text(f"💼 Баланс: {data['balance']} ₽")

async def history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.message.from_user.id)
    data = db.get(user_id, {"history": []})
    text = "📖 Последние операции:
"
    for item in data["history"][-10:][::-1]:
        text += f"{item['date']} — {item['amount']} ₽ ({item['category']})
"
    await update.message.reply_text(text if data["history"] else "История пуста.")

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.message.from_user.id)
    history = db.get(user_id, {}).get("history", [])
    days = defaultdict(int)
    for item in history:
        days[item['day']] += item['amount']
    text = "📊 Статистика по дням:
"
    for day, amount in sorted(days.items(), reverse=True)[-7:]:
        text += f"{day}: {amount} ₽
"
    await update.message.reply_text(text)

async def stats_by_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.message.from_user.id)
    history = db.get(user_id, {}).get("history", [])
    cat = defaultdict(int)
    for item in history:
        cat[item['category']] += item['amount']
    text = "📊 По категориям:
"
    for c, amount in sorted(cat.items(), key=lambda x: -abs(x[1])):
        text += f"{c}: {amount} ₽
"
    await update.message.reply_text(text)

async def export(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.message.from_user.id)
    history = db.get(user_id, {}).get("history", [])
    filename = f"{user_id}_export.csv"
    with open(filename, "w", newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["Дата", "Сумма", "Категория", "День"])
        for item in history:
            writer.writerow([item['date'], item['amount'], item['category'], item['day']])
    await update.message.reply_document(document=open(filename, "rb"))
    os.remove(filename)

async def advice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.message.from_user.id)
    history = db.get(user_id, {}).get("history", [])
    cat = defaultdict(int)
    for item in history:
        if item['amount'] < 0:
            cat[item['category']] += -item['amount']
    if not cat:
        await update.message.reply_text("👍 Ты пока хорошо контролируешь траты!")
        return
    worst = max(cat.items(), key=lambda x: x[1])
    await update.message.reply_text(f"🧠 Совет: Твоя большая категория трат — {worst[0]}.
Может, попробуем сократить её?")

async def add_goal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.message.from_user.id)
    try:
        parts = update.message.text.split(maxsplit=2)
        amount = int(parts[1])
        name = parts[2]
        user_data = db.get(user_id, {"goals": []})
        user_data["goals"].append({"target": amount, "name": name})
        db[user_id] = user_data
        await update.message.reply_text(f"🎯 Цель добавлена: {name} — {amount} ₽")
    except:
        await update.message.reply_text("❗ Пример: /add_goal 10000 отпуск")

async def goals(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.message.from_user.id)
    goals = db.get(user_id, {}).get("goals", [])
    if not goals:
        await update.message.reply_text("🎯 Целей пока нет.")
        return
    text = "📌 Твои цели:
"
    for g in goals:
        text += f"• {g['name']}: {g['target']} ₽
"
    await update.message.reply_text(text)

async def family_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    all_stats = []
    for key in db.keys():
        data = db[key]
        name = f"👤 {key}"
        balance = data.get("balance", 0)
        all_stats.append(f"{name}: {balance} ₽")
    await update.message.reply_text("👨‍👩‍👧 Семейный бюджет:
" + "
".join(all_stats))

app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("help", help_command))
app.add_handler(CommandHandler("balance", balance))
app.add_handler(CommandHandler("history", history))
app.add_handler(CommandHandler("stats", stats))
app.add_handler(CommandHandler("stats_by_category", stats_by_category))
app.add_handler(CommandHandler("export", export))
app.add_handler(CommandHandler("advice", advice))
app.add_handler(CommandHandler("add_goal", add_goal))
app.add_handler(CommandHandler("goals", goals))
app.add_handler(CommandHandler("family_stats", family_stats))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

print("🚀 FinBroBot 10 функций активны!")
app.run_polling()
