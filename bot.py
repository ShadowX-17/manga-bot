import os
import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

BOT_TOKEN = os.environ.get("BOT_TOKEN")

# --- دوال المانغا ---
def search_manga(query):
    try:
        url = f"https://api.mangadx.org/v2/manga/search?q={query}"
        r = requests.get(url, timeout=20)
        data = r.json()
        return data.get("mangas", [])[:10]
    except Exception as e:
        print(f"Search error: {e}")
        return []

def get_chapters(manga_id):
    try:
        url = f"https://api.mangadx.org/v2/manga/{manga_id}/chapters"
        r = requests.get(url, timeout=20)
        return r.json().get("chapters", [])[:20]
    except:
        return []

# --- أوامر البوت ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("أهلا! أنا ShadowX_bot 😎\nصيفط ليا سمية أي مانغا بالعربية ولا بالإنجليزية ونقلب ليك عليها.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.message.text
    await update.message.reply_text(f"كنقلب على '{query}'... ثانية ⏳")
    mangas = search_manga(query)
    if not mangas:
        await update.message.reply_text("ما لقيت والو، جرب سمية أخرى.")
        return
    text = "لقيت هادو:\n\n"
    for m in mangas:
        text += f"📚 {m.get('title')} - ID: {m.get('id')}\n"
    text += "\nصيفط ليا الـ ID باش نجيب ليك الشابترات."
    await update.message.reply_text(text)

# --- تشغيل البوت ---
if __name__ == "__main__":
    if not BOT_TOKEN:
        print("BOT_TOKEN ما كاينش!")
        exit(1)
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Bot is running...")
    app.run_polling()
