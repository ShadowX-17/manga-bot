import os, requests, urllib.parse, json
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN", "حط_التوكن_ديالك_هنا")

def proxied(url):
    return "https://corsproxy.io/?url=" + urllib.parse.quote(url, safe="")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔥 سلام! صيفط ليا سميت المانغا وأنا نجيب ليك الفصول")

async def search_manga(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.message.text.strip()
    if query.startswith("/"):
        return
    await update.message.reply_text(f"كنقلب على: {query} ...")
    try:
        # 1. البحث مباشرة بلا بروكسي - هو اللي خدام
        api_url = f"https://api.comick.io/v1.0/search?q={urllib.parse.quote(query)}&limit=5"
        r = requests.get(api_url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        data = r.json()
        # إلا جا على شكل نص، نحولو
        if isinstance(data, str):
            data = json.loads(data)
        # إلا جا على شكل dict، ناخدو اللي لداخل
        if isinstance(data, dict):
            data = data.get("results") or data.get("data") or data.get("comics") or []
        
        if not data:
            await update.message.reply_text("ما لقيت والو 😢 جرب سميت أخرى")
            return
        
        text = "لقيت ليك:\n\n"
        for m in data:
            if not isinstance(m, dict):
                continue
            title = m.get("title", "بدون عنوان")
            slug = m.get("slug", "")
            text += f"📖 {title}\n🔗 https://comick.io/comic/{slug}\n\n"
        await update.message.reply_text(text)
    except Exception as e:
        await update.message.reply_text(f"وقع مشكل، عاود جرب: {e}")

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, search_manga))
    print("Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
