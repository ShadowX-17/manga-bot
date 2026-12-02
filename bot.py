import os, re, requests
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters

BOT_TOKEN = os.getenv("BOT_TOKEN")
HEADERS = {"User-Agent": "Mozilla/5.0"}

def search_manga(q):
    r = requests.get("https://api.mangadex.org/manga", params={"title": q, "limit": 5}, headers=HEADERS, timeout=20).json()
    out=[]
    for m in r.get("data",[]):
        t=m["attributes"]["title"]
        title=t.get("en") or list(t.values())[0]
        out.append((m["id"], title))
    return out

def get_chapters(mid):
    r = requests.get(f"https://api.mangadex.org/manga/{mid}/feed", params={"limit": 100, "translatedLanguage[]": ["en"], "order[chapter]": "asc"}, headers=HEADERS, timeout=25).json()
    chs=[]
    seen=set()
    for c in r.get("data",[]):
        num=c["attributes"].get("chapter")
        if not num or num in seen: continue
        try: float(num)
        except: continue
        seen.add(num)
        chs.append({"num": num, "id": c["id"]})
    chs.sort(key=lambda x: float(x["num"]))
    return chs

def get_pages(cid):
    try:
        j=requests.get(f"https://api.mangadex.org/at-home/server/{cid}", headers=HEADERS, timeout=20).json()
        base=j["baseUrl"]; h=j["chapter"]["hash"]
        data=j["chapter"].get("data") or j["chapter"].get("dataSaver") or []
        return [f"{base}/data/{h}/{p}" for p in data]
    except: return []

def make_kb(chs, page):
    per=10
    start=page*per
    kb=[[InlineKeyboardButton(f"📖 الفصل {c['num']}", callback_data=f"C|{c['id']}|{c['num']}")] for c in chs[start:start+per]]
    kb=[[b] for b in [x for s in kb for x in s]]
    nav=[]
    if page>0: nav.append(InlineKeyboardButton("⬅️ السابق", callback_data=f"P|{page-1}"))
    if start+per < len(chs): nav.append(InlineKeyboardButton("التالي ➡️", callback_data=f"P|{page+1}"))
    if nav: kb.append(nav)
    return InlineKeyboardMarkup(kb)

async def send_chapter(chat_id, cid, num, context):
    await context.bot.send_message(chat_id=chat_id, text=f"📸 جاري إرسال الفصل {num}...")
    urls=get_pages(cid)
    if not urls:
        await context.bot.send_message(chat_id=chat_id, text=f"⚠️ الفصل {num} ما فيهش صور (Solo Leveling محذوفة من MangaDex). جرب One Piece أو Naruto باش تتأكد أن البوت خدام.")
        return
    await context.bot.send_message(chat_id=chat_id, text=f"وجدت {len(urls)} صفحة")
    for u in urls[:30]:
        try: await context.bot.send_photo(chat_id=chat_id, photo=u)
        except: pass
    await context.bot.send_message(chat_id=chat_id, text="✅ انتهى")

async def start(update, context):
    await update.message.reply_text("مرحبا بك ف ShadowX\nأرسل اسم المانجا")

async def handle_msg(update, context):
    text=update.message.text.strip()
    
    # --- هذا هو الإصلاح ديال الفصل 1 ---
    # إلا لقى كلمة فصل أو chap أو رقم صغير وكان مختار مانجا من قبل
    match = re.search(r'(\d+(\.\d+)?)', text)
    is_chapter_request = match and ("فصل" in text or "chap" in text.lower() or text.isdigit() or (len(text)<=4 and match))
    
    if is_chapter_request and "chapters" in context.user_data:
        wanted = match.group(1)
        # يقلب على الفصل المطلوب
        for c in context.user_data["chapters"]:
            if c["num"] == wanted or c["num"] == str(int(float(wanted))) if '.' not in wanted else False:
                await send_chapter(update.effective_chat.id, c["id"], c["num"], context)
                return
        # إلا ما لقاهش
        await update.message.reply_text(f"ما لقيتش الفصل {wanted}، اختار من الأزرار لتحت 👇")
        return
    # --- نهاية الإصلاح ---

    await update.message.reply_text(f"🔍 جاري البحث عن {text}...")
    res=search_manga(text)
    if not res: await update.message.reply_text("ما لقيتش"); return
    context.user_data["search_res"]=res
    kb=[[InlineKeyboardButton(f"📚 {t[:35]}", callback_data=f"M|{i}")] for i,t in res]
    await update.message.reply_text("اختر المانجا:", reply_markup=InlineKeyboardMarkup(kb))

async def btns(update, context):
    q=update.callback_query; await q.answer()
    d=q.data
    if d.startswith("M|"):
        idx=int(d.split("|")[1])
        mid,title=context.user_data["search_res"][idx]
        await q.edit_message_text(f"✅ {title} - جاري جلب الفصول...")
        chs=get_chapters(mid)
        if not chs: await q.message.reply_text("ما كاينش فصول، جرب مانجا أخرى"); return
        context.user_data["chapters"]=chs
        await q.message.reply_text(f"📖 {title} - {len(chs)} فصل - اختر:", reply_markup=make_kb(chs, 0))
    elif d.startswith("P|"):
        page=int(d.split("|")[1])
        await q.edit_message_text(f"📖 الفصول - صفحة {page+1}", reply_markup=make_kb(context.user_data["chapters"], page))
    elif d.startswith("C|"):
        _, cid, num = d.split("|")
        await send_chapter(q.message.chat_id, cid, num, context)

def main():
    app=Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(btns))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_msg))
    app.run_polling()

if __name__=="__main__": main()
