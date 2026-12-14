import os
import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

# التوكن كنجيبوه من Environment Variables ديال FadeHost، ماشي من الكود
TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    print("❌ خطأ: BOT_TOKEN ما كاينش فـ Environment Variables")
    print("سير لـ FadeHost > Environment Variables و زيد BOT_TOKEN = التوكن ديالك")
    exit()

HEADERS = {"User-Agent": "ShadowX-Bot/2.0"}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("سلام 🔥\nأنا ShadowX V2\nصيفط ليا سميت المانغا، وأنا نجيب ليك الفصول")

def search_manga(query):
    try:
        r = requests.get(
            "https://api.mangadex.org/manga",
            params={"title": query, "limit": 10, "includes[]": "cover_art", "availableTranslatedLanguage[]": ["en", "ar"]},
            headers=HEADERS, timeout=20
        )
        if r.status_code != 200:
            print(f"Search status: {r.status_code}")
            return []
        data = r.json()
        return data.get("data", [])
    except Exception as e:
        print("Search error:", e)
        return []

async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.message.text.strip()
    if query.startswith("/"):
        return
    await update.message.reply_text(f"كنقلب على: {query} ...")
    results = search_manga(query)
    if not results:
        await update.message.reply_text("ما لقيتش نتائج، جرب سمية أخرى بالإنجليزية بحال Naruto")
        return

    keyboard = []
    for m in results:
        attrs = m.get("attributes", {})
        titles = attrs.get("title", {})
        title = titles.get("en") or titles.get("ja-ro") or (list(titles.values())[0] if titles else "بدون عنوان")
        keyboard.append([InlineKeyboardButton(title[:60], callback_data=f"manga_{m['id']}")])

    await update.message.reply_text("شنو بغيتي؟ اختار:", reply_markup=InlineKeyboardMarkup(keyboard))

async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    manga_id = q.data.replace("manga_", "")
    try:
        r = requests.get(
            "https://api.mangadex.org/manga/" + manga_id + "/feed",
            params={"translatedLanguage[]": ["en"], "order[chapter]": "asc", "limit": 20},
            headers=HEADERS, timeout=20
        )
        chapters = r.json().get("data", [])
        if not chapters:
            await q.message.reply_text("ما لقيتش فصول بالإنجليزية لهاد المانغا")
            return
        text = "الفصول الأولى:\n\n"
        for c in chapters[:15]:
            num = c["attributes"].get("chapter", "?")
            text += f"فصل {num}\n"
        await q.message.reply_text(text)
    except Exception as e:
        await q.message.reply_text(f"وقع مشكل فـ جلب الفصول: {e}")

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
app.add_handler(CallbackQueryHandler(on_button))
print("✅ Bot V2 started...")
app.run_polling()
