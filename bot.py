import os, re, time, requests
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters

BOT_TOKEN = os.getenv("BOT_TOKEN")
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def safe_json_get(url, params):
    for _ in range(3):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=20)
            if r.status_code == 429:
                time.sleep(2)
                continue
            if r.status_code != 200:
                print(f"MangaDex status {r.status_code}: {r.text[:100]}")
                time.sleep(1)
                continue
            if not r.text: continue
            return r.json()
        except Exception as e:
            print(f"retry error: {e}")
            time.sleep(1)
    return None

def search_manga(q):
    data = safe_json_get("https://api.mangadex.org/manga", {"title": q, "limit": 5})
    if not data: return []
    out=[]
    for m in data.get("data",[]):
        title = m["attributes"]["title"]
        t = title.get("en") or title.get("ja-ro") or list(title.values())[0]
        out.append((m["id"], t[:35]))
    return out

def get_chapters(mid):
    data = safe_json_get(f"https://api.mangadex.org/manga/{mid}/feed", {"limit": 100, "translatedLanguage[]": ["en"], "order[chapter]":"asc"})
    if not data: return []
    seen=set(); out=[]
    for c in data.get("data",[]):
        n=c["attributes"].get("chapter")
        if not n or n in seen: continue
        try: float(n)
        except: continue
        seen.add(n); out.append((n, c["id"]))
    out.sort(key=lambda x: float(x[0]))
    return out

def get_pages(cid):
    try:
        j = safe_json_get(f"https://api.mangadex.org/at-home/server/{cid}", {})
        if not j: return []
        base=j["baseUrl"]; h=j["chapter"]["hash"]
        data=j["chapter"].get("data") or []
        return [f"{base}/data/{h}/{p}" for p in data][:25]
    except: return []

async def start(u,c):
    c.user_data.clear()
    await u.message.reply_text("مرحبا ف ShadowX ✅\nأرسل اسم المانجا")

async def msg(u,c):
    txt=u.message.text.strip()
    # فصل؟
    m=re.search(r'\d+', txt)
    if m and "chaps" in c.user_data and ("فصل" in txt or txt.isdigit()):
        num=m.group(0)
        for n,cid in c.user_data["chaps"]:
            if n==num:
                await u.message.reply_text(f"📸 جاري إرسال الفصل {num}...")
                urls=get_pages(cid)
                if not urls:
                    await u.message.reply_text("⚠️ هاد الفصل ما فيهش صور (محذوف)")
                    return
                for p in urls:
                    try: await c.bot.send_photo(chat_id=u.effective_chat.id, photo=p)
                    except: pass
                await u.message.reply_text("✅ انتهى")
                return
        await u.message.reply_text(f"ما لقيتش الفصل {num}")
        return

    await u.message.reply_text(f"🔍 كنقلب على {txt}...")
    res=search_manga(txt)
    if not res:
        await u.message.reply_text("⚠️ MangaDex ما جاوبش دابا (بلوك مؤقت). عاود جرب من بعد دقيقة، ولا جرب اسم آخر: One Piece")
        return
    c.user_data["res"]=res
    kb=[[InlineKeyboardButton(f"📚 {t}", callback_data=f"M{i}")] for i,t in enumerate(res)]
    await u.message.reply_text("ختار المانجا:", reply_markup=InlineKeyboardMarkup(kb))

async def btn(u,c):
    q=u.callback_query; await q.answer()
    d=q.data
    if d.startswith("M"):
        idx=int(d[1:])
        mid,title=c.user_data["res"][idx]
        await q.edit_message_text(f"✅ {title} - كنقلب على الفصول...")
        ch=get_chapters(mid)
        if not ch:
            await q.message.reply_text("ما كاينش فصول، جرب مانجا أخرى")
            return
        c.user_data["chaps"]=ch
        kb=[[InlineKeyboardButton(f"📖 الفصل {n}", callback_data=f"C{n}")] for n,cid in ch[:10]]
        if len(ch)>10: kb.append([InlineKeyboardButton("التالي ➡️", callback_data="NX10")])
        await q.message.reply_text(f"{title} - {len(ch)} فصل:", reply_markup=InlineKeyboardMarkup(kb))
    elif d.startswith("NX"):
        page=int(d[2:]); ch=c.user_data["chaps"]
        sl=ch[page:page+10]
        kb=[[InlineKeyboardButton(f"📖 الفصل {n}", callback_data=f"C{n}")] for n,cid in sl]
        nav=[]
        if page>0: nav.append(InlineKeyboardButton("⬅️ السابق", callback_data=f"NX{page-10}"))
        if page+10 < len(ch): nav.append(InlineKeyboardButton("التالي ➡️", callback_data=f"NX{page+10}"))
        if nav: kb.append(nav)
        await q.edit_message_text(f"الفصول {page+1}-{page+10}:", reply_markup=InlineKeyboardMarkup(kb))
    elif d.startswith("C"):
        num=d[1:]
        for n,cid in c.user_data["chaps"]:
            if n==num:
                await q.message.reply_text(f"📸 جاري إرسال الفصل {num}...")
                for p in get_pages(cid):
                    try: await c.bot.send_photo(chat_id=q.message.chat_id, photo=p)
                    except: pass
                await q.message.reply_text("✅ انتهى")
                break

def main():
    app=Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(btn))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, msg))
    app.run_polling()

if __name__=="__main__": main()
