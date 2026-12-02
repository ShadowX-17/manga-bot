import os, requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

BOT_TOKEN = os.getenv("BOT_TOKEN")

def search_manga(query):
    try:
        url = "https://api.mangadex.org/manga"
        params = {"title": query, "limit": 5, "contentRating[]": ["safe","suggestive"], "order[relevance]": "desc"}
        r = requests.get(url, params=params, timeout=15).json()
        res = []
        for m in r.get("data", []):
            title = m["attributes"]["title"].get("en") or list(m["attributes"]["title"].values())[0]
            res.append({"id": m["id"], "title": title})
        return res
    except as e:
        print(e)
        return []

def get_chapters(manga_id):
    try:
        url = f"https://api.mangadex.org/manga/{manga_id}/feed"
        params = {"limit": 10, "translatedLanguage[]": "en", "order[chapter]": "desc", "contentRating[]": ["safe","suggestive"]}
        r = requests.get(url, params=params, timeout=15).json()
        return r.get("data", [])
    except:
        return []

def get_pages(chapter_id):
    try:
        # نجيبو السيرفر ديال الصور
        r = requests.get(f"https://api.mangadex.org/at-home/server/{chapter_id}", timeout=15).json()
        base = r["baseUrl"]
        hash = r["chapter"]["hash"]
        pages = r["chapter"]["data"] # جودة عادية
        # نبني الروابط
        urls = [f"{base}/data/{hash}/{p}" for p in pages]
        return urls
    except Exception as e:
        print(f"Pages error {e}")
        return []

async def start(update, context):
    await update.message.reply_text("😎 أنا ShadowX_bot\nصيفط سمية المانغا وغادي نجيب لك الصور ديالها هنا نيشان!")

async def handle_message(update, context):
    q = update.message.text.strip()
    if q.startswith("/"): return
    await update.message.reply_text(f"⏳ كنقلب على '{q}'...")
    mangas = search_manga(q)
    if not mangas:
        await update.message.reply_text("ما لقيت والو 😕 جرب: Naruto, Solo Leveling, One Piece")
        return
    kb = [[InlineKeyboardButton(f"📖 {m['title']}", callback_data=f"m_{m['id']}")] for m in mangas]
    await update.message.reply_text("ختار المانغا:", reply_markup=InlineKeyboardMarkup(kb))

async def buttons(update, context):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data.startswith("m_"): # ختار مانغا -> نجيبو الفصول
        manga_id = data[2:]
        await query.edit_message_text("⏳ كنجيب الفصول...")
        chapters = get_chapters(manga_id)
        if not chapters:
            await query.edit_message_text("ما لقيتش فصول لهاد المانغا.")
            return
        kb = []
        for c in chapters[:10]:
            num = c["attributes"].get("chapter", "?")
            t = c["attributes"].get("title", "")[:20]
            label = f"فصل {num} {t}"
            kb.append([InlineKeyboardButton(label, callback_data=f"c_{c['id']}")])
        await query.edit_message_text("ختار الفصل باش نجيب الصور:", reply_markup=InlineKeyboardMarkup(kb))

    elif data.startswith("c_"): # ختار فصل -> نجيبو الصور
        chap_id = data[2:]
        await query.edit_message_text("⏳ كنوجد لك الصور... غادي نبدا نصيفط دابا 📸")
        urls = get_pages(chap_id)
        if not urls:
            await context.bot.send_message(chat_id=query.message.chat_id, text="مقدرتش نجيب الصور ديال هاد الفصل، جرب فصل آخر.")
            return
        
        # نصيفط أول 10 صور باش ما نبلوكيش البوت
        # تيليجرام كيسمح ب 10 صور فدقة
        try:
            # نصيفطوهم على دفعات
            await context.bot.send_message(chat_id=query.message.chat_id, text=f"جبت {len(urls)} صفحة، كنصيفط أول 10...")
            # نحملو الصور ونصيفطوهم
            for i in range(0, min(10, len(urls)), 5): # كل 5 صور
                batch = urls[i:i+5]
                media = []
                for u in batch:
                    media.append(u) # غادي نصيفطوهم كروابط مباشرة تيليجرام كيقراهم
                
                # طريقة ساهلة: نصيفط كل صورة بوحدها باش ما يوقعش مشكل
                for img_url in batch:
                    await context.bot.send_photo(chat_id=query.message.chat_id, photo=img_url)
            
            await context.bot.send_message(chat_id=query.message.chat_id, text="✅ سالينا! بغيتي فصل آخر؟ صيفط سمية المانغا عاود.")
        except Exception as e:
            print(e)
            await context.bot.send_message(chat_id=query.message.chat_id, text=f"وقع مشكل فالصور: {e}")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Bot running with images...")
    app.run_polling()

if __name__ == "__main__":
    main()
