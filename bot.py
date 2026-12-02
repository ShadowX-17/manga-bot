import os, requests
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

BOT_TOKEN = os.getenv("BOT_TOKEN")

def search_manga(q):
    try:
        r = requests.get("https://api.mangadex.org/manga", params={"title": q, "limit": 5}, timeout=15).json()
        out = []
        for m in r.get("data", []):
            t = m["attributes"]["title"]
            title = t.get("en") or list(t.values())[0]
            out.append({"id": m["id"], "title": title})
        return out
    except Exception as e:
        print(e)
        return []

def get_chapters(mid):
    try:
        r = requests.get(f"https://api.mangadex.org/manga/{mid}/feed", params={"limit": 10, "translatedLanguage[]": "en", "order[chapter]": "desc"}, timeout=15).json()
        return r.get("data", [])
    except:
        return []

def get_pages(cid):
    try:
        r = requests.get(f"https://api.mangadex.org/at-home/server/{cid}", timeout=15).json()
        return [f'{r["baseUrl"]}/data/{r["chapter"]["hash"]}/{p}' for p in r["chapter"]["data"]]
    except:
        return []

async def start(update, context):
    await update.message.reply_text(
        "السلام عليكم ورحمة الله وبركاته\n\n"
        "أهلاً بك في بوت المانجا الخاص بك!\n"
        "أرسل لي اسم المانجا التي تريد قراءتها، وسأقوم بجلبها لك على شكل صور مباشرة هنا."
    )

async def handle_msg(update, context):
    q = update.message.text
    if q.startswith("/"): return
    await update.message.reply_text(f"جاري البحث عن '{q}'... الرجاء الانتظار قليلاً.")
    res = search_manga(q)
    if not res:
        await update.message.reply_text("عذراً، لم أجد أي نتيجة. حاول البحث باسم آخر مثل: Naruto أو One Piece")
        return
    kb = [[InlineKeyboardButton(f"📖 {m['title']}", callback_data=f"m_{m['id']}")] for m in res]
    await update.message.reply_text("تم العثور على النتائج التالية، الرجاء اختيار واحدة:", reply_markup=InlineKeyboardMarkup(kb))

async def btns(update, context):
    q = update.callback_query
    await q.answer()
    d = q.data
    if d.startswith("m_"):
        mid = d[2:]
        await q.edit_message_text("جاري جلب قائمة الفصول، انتظر لحظة...")
        chs = get_chapters(mid)
        kb = [[InlineKeyboardButton(f"الفصل {c['attributes'].get('chapter','?')}", callback_data=f"c_{c['id']}")] for c in chs[:10]]
        await q.edit_message_text("تم جلب الفصول، الرجاء اختيار الفصل الذي تود قراءته:", reply_markup=InlineKeyboardMarkup(kb))
    elif d.startswith("c_"):
        cid = d[2:]
        await q.edit_message_text("جاري تجهيز صور الفصل... سيتم إرسالها الآن 📸")
        urls = get_pages(cid)
        if not urls:
            await context.bot.send_message(chat_id=q.message.chat_id, text="حدث خطأ أثناء جلب الصور، حاول اختيار فصل آخر.")
            return
        await context.bot.send_message(chat_id=q.message.chat_id, text=f"تم العثور على {len(urls)} صفحة، سيتم إرسال أول 10 صفحات.")
        for u in urls[:10]:
            try:
                await context.bot.send_photo(chat_id=q.message.chat_id, photo=u)
            except:
                pass
        await context.bot.send_message(chat_id=q.message.chat_id, text="✅ انتهى عرض الفصل. إذا أردت فصلاً آخر، أرسل اسم المانجا من جديد.")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(btns))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_msg))
    app.run_polling()

if __name__ == "__main__":
    main()
