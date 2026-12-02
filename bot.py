import os
import requests
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

BOT_TOKEN = os.getenv("BOT_TOKEN")

def search_manga(q):
    try:
        url = "https://api.mangadex.org/manga"
        res = requests.get(url, params={"title": q, "limit": 5}, timeout=15)
        data = res.json()
        out = []
        for m in data.get("data", []):
            titles = m["attributes"]["title"]
            title = titles.get("en") or list(titles.values())[0]
            out.append({"id": m["id"], "title": title})
        return out
    except Exception as e:
        print(e)
        return []

def get_chapters(mid):
    try:
        url = f"https://api.mangadex.org/manga/{mid}/feed"
        res = requests.get(url, params={"limit": 10, "translatedLanguage[]": "en", "order[chapter]": "desc"}, timeout=15)
        return res.json().get("data", [])
    except:
        return []

def get_pages(cid):
    try:
        url = f"https://api.mangadex.org/at-home/server/{cid}"
        res = requests.get(url, timeout=15)
        j = res.json()
        base = j["baseUrl"]
        h = j["chapter"]["hash"]
        pages = j["chapter"]["data"]
        links = []
        for p in pages:
            links.append(f"{base}/data/{h}/{p}")
        return links
    except:
        return []

async def start(update, context):
    await update.message.reply_text("السلام عليكم\nأهلا بك في بوت المانجا\nأرسل لي اسم المانجا وسأجلبها لك صورا مباشرة.")

async def handle_msg(update, context):
    q = update.message.text
    if q.startswith("/"):
        return
    await update.message.reply_text(f"جاري البحث عن {q}...")
    res = search_manga(q)
    if not res:
        await update.message.reply_text("لم أجد أي نتيجة، جرب Naruto")
        return
    kb = []
    for m in res:
        kb.append([InlineKeyboardButton(f"📖 {m['title']}", callback_data=f"m_{m['id']}")])
    await update.message.reply_text("اختر من النتائج:", reply_markup=InlineKeyboardMarkup(kb))

async def btns(update, context):
    cq = update.callback_query
    await cq.answer()
    d = cq.data
    if d.startswith("m_"):
        mid = d[2:]
        await cq.edit_message_text("جاري جلب الفصول...")
        chs = get_chapters(mid)
        kb = []
        for c in chs[:10]:
            num = c["attributes"].get("chapter", "?")
            kb.append([InlineKeyboardButton(f"الفصل {num}", callback_data=f"c_{c['id']}")])
        await cq.edit_message_text("اختر الفصل:", reply_markup=InlineKeyboardMarkup(kb))
    elif d.startswith("c_"):
        cid = d[2:]
        await cq.edit_message_text("جاري تجهيز الصور... 📸")
        urls = get_pages(cid)
        await context.bot.send_message(chat_id=cq.message.chat_id, text=f"وجدت {len(urls)} صفحة")
        for u in urls[:10]:
            try:
                await context.bot.send_photo(chat_id=cq.message.chat_id, photo=u)
            except:
                pass
        await context.bot.send_message(chat_id=cq.message.chat_id, text="✅ انتهى")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(btns))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_msg))
    app.run_polling()

if __name__ == "__main__":
    main()

# تحديث نهائي - نسخة الفصحى مع الصور
