import os, re, requests
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters

BOT_TOKEN = os.getenv("BOT_TOKEN")
HEADERS = {"User-Agent": "Mozilla/5.0"}

def search_comick(q):
    try:
        r = requests.get(f"https://api.comick.io/v1.0/search?q={q}&type=comic&limit=5", headers=HEADERS, timeout=20).json()
        out=[]
        for m in r:
            if m.get("title"):
                out.append((m["hid"], m["title"], m.get("slug")))
        return out
    except Exception as e:
        print(f"search err {e}")
        return []

def get_chapters_comick(hid):
    try:
        url = f"https://api.comick.io/comic/{hid}/chapters?lang=en&limit=100&chap-order=1"
        r = requests.get(url, headers=HEADERS, timeout=20).json()
        chs = r.get("chapters", [])
        out=[]
        seen=set()
        for c in chs:
            n = str(c.get("chap") or "")
            if not n or n in seen: continue
            try: float(n)
            except: continue
            seen.add(n)
            out.append((n, c["hid"]))
        out.sort(key=lambda x: float(x[0]))
        return out
    except Exception as e:
        print(f"chap err {e}")
        return []

def get_pages_comick(chid):
    try:
        r = requests.get(f"https://api.comick.io/chapter/{chid}/get_images", headers=HEADERS, timeout=20).json()
        # r has images
        imgs=[]
        for im in r:
            url = im.get("url") or im.get("b2key")
            if url:
                if url.startswith("/"): url = f"https://meo.comick.pictures{url}"
                imgs.append(url)
        return imgs[:25]
    except Exception as e:
        print(f"page err {e}")
        return []

async def start(u,c):
    c.user_data.clear()
    await u.message.reply_text("✅ ShadowX خدام بمصدر جديد!\nأرسل اسم المانجا: Naruto / One Piece / Solo Leveling")

async def msg(u,c):
    txt=u.message.text.strip()
    # هل هو طلب فصل؟
    m=re.search(r'\d+(\.\d+)?', txt)
    is_chap = m and ("فصل" in txt or txt.isdigit() or "chap" in txt.lower())
    if is_chap and "chaps" in c.user_data:
        wanted=m.group(0)
        for n,cid in c.user_data["chaps"]:
            if n==wanted:
                await send_pages(u.effective_chat.id, cid, n, c)
                return
        await u.message.reply_text(f"ما لقيتش الفصل {wanted} - اختار من الأزرار")
        return

    await u.message.reply_text(f"🔍 كنقلب على {txt} فـ Comick...")
    res=search_comick(txt)
    if not res:
        await u.message.reply_text("ما لقيتش، جرب: Naruto")
        return
    c.user_data["res"]=res
    kb=[[InlineKeyboardButton(f"📚 {t[:35]}", callback_data=f"M{i}")] for i,t,s in res]
    await u.message.reply_text("ختار المانجا:", reply_markup=InlineKeyboardMarkup(kb))

async def send_pages(chat_id, chid, num, context):
    await context.bot.send_message(chat_id=chat_id, text=f"📸 جاري إرسال الفصل {num}...")
    urls=get_pages_comick(chid)
    if not urls:
        await context.bot.send_message(chat_id=chat_id, text=f"⚠️ الفصل {num} ما فيهش صور فهاد المصدر")
        return
    await context.bot.send_message(chat_id=chat_id, text=f"وجدت {len(urls)} صفحة")
    for u in urls:
        try:
            await context.bot.send_photo(chat_id=chat_id, photo=u)
        except Exception as e:
            print(f"send photo err {e}")
            # جرب كـ document إلا فشل
            try: await context.bot.send_document(chat_id=chat_id, document=u)
            except: pass
    await context.bot.send_message(chat_id=chat_id, text="✅ انتهى")

async def btn(u,c):
    q=u.callback_query; await q.answer()
    d=q.data
    if d.startswith("M"):
        idx=int(d[1:])
        hid,title,slug=c.user_data["res"][idx]
        await q.edit_message_text(f"✅ {title}\nجاري جلب الفصول...")
        chs=get_chapters_comick(hid)
        if not chs:
            await q.message.reply_text("ما كاينش فصول إنجليزية، جرب مانجا أخرى")
            return
        c.user_data["chaps"]=chs
        kb=[[InlineKeyboardButton(f"📖 الفصل {n}", callback_data=f"C{n}")] for n,cid in chs[:10]]
        if len(chs)>10:
            kb.append([InlineKeyboardButton("التالي ➡️", callback_data="NX10")])
        await q.message.reply_text(f"📖 {title} - {len(chs)} فصل:", reply_markup=InlineKeyboardMarkup(kb))
    elif d.startswith("NX"):
        page=int(d[2:]); chs=c.user_data["chaps"]
        sl=chs[page:page+10]
        kb=[[InlineKeyboardButton(f"📖 الفصل {n}", callback_data=f"C{n}")] for n,cid in sl]
        nav=[]
        if page>0: nav.append(InlineKeyboardButton("⬅️ السابق", callback_data=f"NX{page-10}"))
        if page+10 < len(chs): nav.append(InlineKeyboardButton("التالي ➡️", callback_data=f"NX{page+10}"))
        if nav: kb.append(nav)
        await q.edit_message_text(f"الفصول {page+1}-{page+10}:", reply_markup=InlineKeyboardMarkup(kb))
    elif d.startswith("C"):
        num=d[1:]
        for n,cid in c.user_data["chaps"]:
            if n==num:
                await send_pages(q.message.chat_id, cid, n, c)
                break

def main():
    app=Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(btn))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, msg))
    app.run_polling()

if __name__=="__main__": main()
