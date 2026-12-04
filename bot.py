import os, requests, urllib.parse
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN", "حط_التوكن_ديالك_هنا")

BASE = "https://api.mangadex.org"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔥 سلام! صيفط ليا سميت المانغا، وأنا نجيب ليك الفصول")

async def search_manga(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.message.text.strip()
    if query.startswith("/"):
        return
    await update.message.reply_text(f"كنقلب على: {query} ...")
    try:
        r = requests.get(f"{BASE}/manga", params={"title": query, "limit": 5, "includes[]": "cover_art"}, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        data = r.json()
        results = data.get("data", [])
        if not results:
            await update.message.reply_text("ما لقيت والو 😢 جرب سميت أخرى بالإنجليزية، مثلا: Naruto")
            return
        text = "لقيت ليك:\n\n"
        for m in results:
            attrs = m.get("attributes", {})
            titles = attrs.get("title", {})
            title = titles.get("en") or list(titles.values())[0] if titles else "بدون عنوان"
            mid = m.get("id", "")
            text += f"📖 {title}\n🆔 `{mid}`\nصيفط ليا هاد الـ ID باش نجيب ليك الفصول\n\n"
        text += "صيفط ليا الـ ID ديال المانغا اللي بغيتي"
        await update.message.reply_text(text)
        # حفظنا النتائج باش منين يصيفط ID نجيبو الفصول
        context.user_data["last_results"] = {m.get("id"): m for m in results}
    except Exception as e:
        await update.message.reply_text(f"وقع مشكل: {e}")

async def get_chapters(update: Update, context: ContextTypes.DEFAULT_TYPE):
    mid = update.message.text.strip()
    # إلا كان ID (طويل و فيه -) نجيبو الفصول
    if len(mid) > 20 and "-" in mid:
        try:
            await update.message.reply_text("كنجيب الفصول...")
            r = requests.get(f"{BASE}/manga/{mid}/feed", params={"limit": 10, "translatedLanguage[]": "en", "order[chapter]": "desc"}, timeout=20)
            chaps = r.json().get("data", [])
            if not chaps:
                await update.message.reply_text("ما لقيت فصول 😢")
                return
            text = "آخر الفصول:\n\n"
            for c in chaps:
                a = c.get("attributes", {})
                text += f"📄 فصل {a.get('chapter', '?')} - {a.get('title', '')}\n🔗 https://mangadex.org/chapter/{c.get('id')}\n\n"
            await update.message.reply_text(text)
            return
        except Exception as e:
            await update.message.reply_text(f"وقع مشكل فالفصول: {e}")
            return
    await search_manga(update, context)

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, get_chapters))
    print("Bot running...")
    app.run_polling()

if __name__ == "__main__":
    main()
