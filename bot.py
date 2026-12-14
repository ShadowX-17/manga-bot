import os
import io
import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    print("❌ BOT_TOKEN ما كاينش")
    exit()

HEADERS = {"User-Agent": "ShadowX-Bot/2.0"}
BASE = "https://api.mangadex.org"

def search_manga(query):
    try:
        r = requests.get(f"{BASE}/manga", params={"title": query, "limit": 10, "includes[]": "cover_art", "availableTranslatedLanguage[]": ["en"]}, headers=HEADERS, timeout=20)
        if r.status_code != 200: return []
        return r.json().get("data", [])
    except Exception as e:
        print("Search error:", e)
        return []

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("سلام 🔥\nأنا ShadowX V2\nصيفط ليا سميت المانغا")

async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.message.text.strip()
    if query.startswith("/"): return
    await update.message.reply_text(f"كنقلب على: {query} ...")
    results = search_manga(query)
    if not results:
        await update.message.reply_text("ما لقيتش نتائج، جرب بالإنجليزية بحال Naruto")
        return
    keyboard = []
    for m in results:
        titles = m.get("attributes", {}).get("title", {})
        title = titles.get("en") or titles.get("ja-ro") or (list(titles.values())[0] if titles else "بدون عنوان")
        keyboard.append([InlineKeyboardButton(title[:60], callback_data=f"manga_{m['id']}")])
    await update.message.reply_text("شنو بغيتي؟ اختار:", reply_markup=InlineKeyboardMarkup(keyboard))

async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = q.data

    # 1. إلا ورك على مانغا -> أزرار الفصول
    if data.startswith("manga_"):
        manga_id = data.replace("manga_", "")
        try:
            r = requests.get(f"{BASE}/manga/{manga_id}/feed", params={"translatedLanguage[]": ["en"], "order[chapter]": "asc", "limit": 30}, headers=HEADERS, timeout=20)
            chapters = r.json().get("data", [])
            if not chapters:
                await q.message.reply_text("ما لقيتش فصول")
                return
            keyboard = []
            for c in chapters:
                num = c["attributes"].get("chapter", "?")
                ch_id = c["id"]
                keyboard.append([InlineKeyboardButton(f"فصل {num}", callback_data=f"chap_{ch_id}")])
            await q.message.reply_text("اختار الفصل باش تقرا 👇", reply_markup=InlineKeyboardMarkup(keyboard))
        except Exception as e:
            await q.message.reply_text(f"مشكل فـ الفصول: {e}")
        return

    # 2. إلا ورك على فصل -> نتيليشارجيو الصفحات و نصيفطوهم
    if data.startswith("chap_"):
        chap_id = data.replace("chap_", "")
        await q.message.reply_text("كنجيب الصفحات... ثانية ⏳")
        try:
            r = requests.get(f"{BASE}/at-home/server/{chap_id}", headers=HEADERS, timeout=20)
            print("at-home:", r.status_code, r.text[:200])
            j = r.json()
            base_url = j["baseUrl"]
            ch_hash = j["chapter"]["hash"]
            pages = j["chapter"]["data"][:5]  # أول 5 صفحات باش نتأكدو
            print(f"لقيت {len(pages)} صفحة")

            for i, p in enumerate(pages):
                url = f"{base_url}/data/{ch_hash}/{p}"
                print(f"كنجيب صفحة {i+1}: {url}")
                img = requests.get(url, headers=HEADERS, timeout=20)
                if img.status_code == 200:
                    await q.message.reply_photo(photo=io.BytesIO(img.content), caption=f"صفحة {i+1}")
                else:
                    await q.message.reply_text(f"صفحة {i+1} ما جاتش: {img.status_code}")

            await q.message.reply_text("هاهما أول 5 صفحات ✅ إلا خدامين قولي ليا نزيدو الباقي")
        except Exception as e:
            print("خطأ القراءة:", e)
            await q.message.reply_text(f"مشكل فـ القراءة: {e}")
        return

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
app.add_handler(CallbackQueryHandler(on_button))
print("✅ Bot V2 started...")
app.run_polling()
