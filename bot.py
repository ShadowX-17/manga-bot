import os, re, json, requests, urllib.parse
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters

BOT_TOKEN = os.getenv("BOT_TOKEN")
HEADERS = {"User-Agent": "Mozilla/5.0"}

def via_proxy(url):
    # هاد البروكسي هو اللي كيهرب من بلوك FadeHost
    proxy_url = f"https://api.allorigins.win/raw?url={urllib.parse.quote(url)}"
    try:
        r = requests.get(proxy_url, headers=HEADERS, timeout=25)
        if r.status_code == 200 and r.text:
            return r.text
    except Exception as e:
        print(f"proxy err {e}")
    return None

def search_manga(q):
    # نجربو بلا بروكسي أولا، إلا فشل نستعمل بروكسي
    urls_to_try = [
        f"https://api.comick.io/v1.0/search?q={q}&type=comic&limit=5",
    ]
    for url in urls_to_try:
        try:
            txt = via_proxy(url)
            if not txt: continue
            data = json.loads(txt)
            out=[]
            for m in data:
                if m.get("title"):
                    out.append((m["hid"], m["title"]))
            if out: return out
        except Exception as e:
            print(f"search parse err {e} txt={txt[:100] if 'txt' in locals() and txt else ''}")
            continue
    return []

def get_chapters(hid):
    url = f"https://api.comick.io/comic/{hid}/chapters?lang=en&limit=100&chap-order=1"
    txt = via_proxy(url)
    if not txt: return []
    try:
        r = json.loads(txt)
        chs = r.get("chapters", [])
        out=[]; seen=set()
        for c in chs:
            n=str(c.get("chap") or "")
            if not n or n in seen: continue
            try: float(n)
            except: continue
            seen.add(n)
            out.append((n, c["hid"]))
        out.sort(key=lambda x: float(x[0]))
        return out
    except: return []

def get_pages(chid):
    url = f"https://api.comick.io/chapter/{chid}/get_images"
    txt = via_proxy(url)
    if not txt: return []
    try:
        data=json.loads(txt)
        imgs=[]
        for im in data:
            u=im.get("url") or ""
            if u.startswith("/"): u=f"https://meo.comick.pictures{u}"
            if u: imgs.append(u)
        return imgs[:20]
    except: return []

async def start(u,c):
    c.user_data.clear()
    await u.message.reply_text("✅ ShadowX - مصدر Comick + Proxy\nأرسل اسم المانجا")

async def msg(u,c):
    txt=u.message.text.strip()
    m=re.search(r'\d+(\.\d+)?', txt)
    if m and "chaps" in c.user_data and ("فصل" in txt or txt.isdigit()):
        wanted=m.group(0)
        for n,cid in c.user_data["chaps"]:
            if n==wanted:
                await send_pages(u.effective_chat.id, cid, n, c)
                return
        return

    await u.message.reply_text(f"🔍 كنقلب على {txt} (عبر بروكسي)...")
    res=search_manga(txt)
    if not res:
        await u.message.reply_text("⚠️ FadeHost مبلوكي بزاف! حتى بالبروكسي ما خدمش. خاصنا نبدلو الاستضافة لـ Render.\nجرب عاود: Naruto")
        return
    c.user_data["res"]=res
    kb=[[InlineKeyboardButton(f"📚 {t[:35]}", callback_data=f"M{i}")] for i,t in enumerate(res)]
    await u.message.reply_text("ختار:", reply_markup=InlineKeyboardMarkup(kb))

async def send_pages(chat_id, chid, num, ctx):
    await ctx.bot.send_message(chat_id=chat_id, text=f"📸 الفصل {num}...")
    urls=get_pages(chid)
    if not urls:
        await ctx.bot.send_message(chat_id=chat_id, text="ما لقيتش الصور")
        return
    for u in urls:
        try: await ctx.bot.send_photo(chat_id=chat_id, photo=u)
        except: pass
    await ctx.bot.send_message(chat_id=chat_id, text="✅ انتهى")

async def btn(u,c):
    q=u.callback_query; await q.answer()
    d=q.data
    if d.startswith("M"):
        idx=int(d[1:])
        hid,title=c.user_data["res"][idx]
        await q.edit_message_text(f"✅ {title} - كنقلب على الفصول...")
        chs=get_chapters(hid)
        if not chs:
            await q.message.reply_text("ما كاينش فصول")
            return
        c.user_data["chaps"]=chs
        kb=[[InlineKeyboardButton(f"📖 {n}", callback_data=f"C{n}")] for n,cid in chs[:10]]
        if len(chs)>10: kb.append([InlineKeyboardButton("التالي ➡️", callback_data="NX10")])
        await q.message.reply_text(f"{title} - {len(chs)} فصل:", reply_markup=InlineKeyboardMarkup(kb))
    elif d.startswith("NX"):
        page=int(d[2:]); chs=c.user_data["chaps"]
        sl=chs[page:page+10]
        kb=[[InlineKeyboardButton(f"📖 {n}", callback_data=f"C{n}")] for n,cid in sl]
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
