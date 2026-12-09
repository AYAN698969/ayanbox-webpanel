#!/usr/bin/env python3
# AYANBOX Web Panel - browser download panel controlled from the admin app
# The admin app (AYANBOX ADMIN) posts plain commands in the "AYAN Admin"
# topic; this server reads them over Telegram and applies them, replying
# back into the same topic so the admin app shows the result.
import asyncio, json, os, threading, time
from flask import Flask, request, render_template_string, Response, redirect
from telethon import TelegramClient, events
from telethon.sessions import StringSession

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION = os.environ.get("TG_SESSION", "")
DRIVE_GROUP = os.environ.get("DRIVE_GROUP", "AYAN Drive")
ADMIN_GROUP = os.environ.get("ADMIN_GROUP", "AYAN Admin")
STATE_FILE = os.environ.get("STATE_FILE", "/tmp/webpanel_state.json")
PORT = int(os.environ.get("PORT", "8080"))

state = {"open": True, "code": ""}
try:
    state.update(json.load(open(STATE_FILE)))
except Exception:
    pass

def save_state():
    try:
        json.dump(state, open(STATE_FILE, "w"))
    except Exception:
        pass

client = TelegramClient(StringSession(SESSION), API_ID, API_HASH)
app = Flask(__name__)

PAGE = """
<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{title}}</title>
<style>
body{font-family:'Noto Sans Bengali',sans-serif;background:#0f1115;color:#e8eaf0;margin:0;padding:0}
.wrap{max-width:760px;margin:0 auto;padding:24px 16px 60px}
.logo{display:flex;align-items:center;gap:10px;margin-bottom:8px}
.logo .dot{width:34px;height:34px;border-radius:10px;background:linear-gradient(135deg,#5b8cff,#9b6bff)}
h1{font-size:22px;margin:0}
.sub{color:#9aa3b5;font-size:14px;margin-bottom:22px}
input,button{font-family:inherit;font-size:16px;border-radius:12px;outline:none}
input{width:100%;box-sizing:border-box;padding:12px 14px;background:#171a21;border:1px solid #2a2f3a;color:#e8eaf0}
button{border:0;background:#5b8cff;color:#fff;padding:11px 18px;cursor:pointer;font-weight:600}
.folder{display:flex;align-items:center;gap:12px;background:#171a21;border:1px solid #232833;
 border-radius:14px;padding:14px;margin:10px 0;text-decoration:none;color:#e8eaf0}
.folder:hover{border-color:#3a4souir}
.folder .ic{font-size:22px}
.folder .meta{margin-left:auto;color:#8a93a6;font-size:13px;white-space:nowrap}
.file{display:flex;align-items:center;gap:12px;padding:12px;border-bottom:1px solid #1d222c}
.file .name{word-break:break-all}
.file .meta{margin-left:auto;color:#8a93a6;font-size:13px;white-space:nowrap}
a.dl{background:#2b62ff;color:#fff;text-decoration:none;border-radius:10px;padding:8px 14px;font-size:14px}
.back{color:#9aa3b5;text-decoration:none;display:inline-block;margin-bottom:14px}
.empty{color:#8a93a6;text-align:center;padding:40px 0}
.closed{text-align:center;padding:80px 16px}
.closed h2{font-size:20px}
</style></head><body><div class="wrap">{{inner|safe}}
</div></body></html>"""

def page(inner, title="AYANBOX"):
    return render_template_string(PAGE, title=title, inner=inner)

FOLDER_ROW = ('<a class="folder" href="/f/{{id}}"><span class="ic">📁</span>'
              '<span>{{name}}</span><span class="meta">{{n}} files</span></a>')
FILE_ROW = ('<div class="file"><span class="ic">📄</span>'
            '<span class="name">{{name}}</span><span class="meta">{{size}}</span>'
            '<a class="dl" href="/dl/{{mid}}">Download</a></div>')

def fmt_size(n):
    for u in ["B", "KB", "MB", "GB"]:
        if n < 1024: return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} TB"

def run(coro):
    return asyncio.run_coroutine_threadsafe(coro, client.loop).result()

def check_gate():
    if not state["open"]:
        return page('<div class="closed"><h2>🚫 সাইট এখন বন্ধ আছে</h2>'
                    '<p style="color:#9aa3b5">Site is closed by the admin. পরে আবার চেষ্টা করুন।</p></div>')
    code = state.get("code", "")
    if code and request.cookies.get("ayancode") != code:
        if request.args.get("c") == code:
            resp = redirect("/")
            resp.set_cookie("ayancode", code, max_age=30*24*3600)
            return resp
        return page('<h1 style="margin-bottom:6px">🔐 Access code</h1>'
                    '<p class="sub">এই সাইটে ঢুকতে অ্যাক্সেস কোড লাগবে।</p>'
                    '<form method="get" action="/"><input name="c" placeholder="Access code" autofocus>'
                    '<div style="height:12px"></div><button style="width:100%">Enter</button></form>')
    return None

@app.route("/")
def index():
    gate = check_gate()
    if gate: return gate
    topics = run(list_topics())
    if not topics:
        return page('<div class="empty">কোনো ফোল্ডার নেই।</div>')
    rows = "".join(render_template_string(FOLDER_ROW, id=t[0], name=t[1], n=t[2]) for t in topics)
    return page('<div class="logo"><div class="dot"></div><h1>AYANBOX</h1></div>'
                '<p class="sub">ব্রাউজার থেকে ফাইল দেখুন ও ডাউনলোড করুন</p>' + rows)

@app.route("/f/<int:tid>")
def folder(tid):
    gate = check_gate()
    if gate: return gate
    files = run(list_files(tid))
    name = run(topic_name(tid))
    rows = "".join(render_template_string(FILE_ROW, name=f[0], size=fmt_size(f[1]), mid=f[2]) for f in files)
    if not rows: rows = '<div class="empty">এই ফোল্ডারে কোনো ফাইল নেই।</div>'
    return page(f'<a class="back" href="/">← সব ফোল্ডার</a><h1 style="font-size:18px">{name}</h1>' + rows,
                title=f"{name} - AYANBOX")

@app.route("/dl/<int:mid>")
def download(mid):
    gate = check_gate()
    if gate: return gate
    doc = run(get_doc(mid))
    if not doc:
        return page('<div class="empty">ফাইল পাওয়া যায়নি।</div>'), 404
    name, size = doc
    def gen():
        import io
        buf = run(stream_doc(mid))
        for chunk in buf:
            yield chunk
    resp = Response(gen(), direct_passthrough=True)
    resp.headers["Content-Type"] = "application/octet-stream"
    resp.headers["Content-Disposition"] = f'attachment; filename="{name}"'
    if size: resp.headers["Content-Length"] = str(size)
    return resp

@app.route("/health")
def health():
    return "ok"

# ---- telegram helpers (coroutines on the telethon loop) ----
_drive = None
_admin = None

async def entities():
    global _drive, _admin
    if _drive is None:
        async for g in client.iter_dialogs():
            if g.is_group and g.title and g.title.strip() == DRIVE_GROUP: _drive = g
            if g.is_group and g.title and g.title.strip() == ADMIN_GROUP: _admin = g
    return _drive, _admin

async def list_topics():
    d, _ = await entities()
    if not d: return []
    out = []
    async for m in client.iter_messages(d, limit=50):
        if m.forum_topic and getattr(m.forum_topic, "title", None):
            tid = m.forum_topic.id
            n = await count_files(d, tid)
            out.append((tid, m.forum_topic.title, n))
    return out[:60]

async def topic_name(tid):
    d, _ = await entities()
    async for m in client.iter_messages(d, limit=60):
        if m.forum_topic and m.forum_topic.id == tid:
            return m.forum_topic.title or "Folder"
    return "Folder"

async def count_files(d, tid):
    n = 0
    async for m in client.iter_messages(d, reply_to=tid, limit=100):
        if m.document: n += 1
    return n

async def list_files(tid):
    d, _ = await entities()
    out = []
    async for m in client.iter_messages(d, reply_to=tid, limit=200):
        if m.document:
            name = "file"
            for a in (m.document.attributes or []):
                if getattr(a, "file_name", None): name = a.file_name
            out.append((name, m.document.size, m.id))
    return out

async def get_doc(mid):
    d, _ = await entities()
    m = await client.get_messages(d, ids=mid)
    if not m or not m.document: return None
    name = "file"
    for a in (m.document.attributes or []):
        if getattr(a, "file_name", None): name = a.file_name
    return name, m.document.size

async def stream_doc(mid):
    d, _ = await entities()
    m = await client.get_messages(d, ids=mid)
    chunks = []
    async for c in client.iter_download(m.document, chunk_size=512*1024):
        chunks.append(c)
    return chunks

# ---- admin commands ----
HELP = ("🛠 ওয়েব প্যানেল কমান্ড:\n"
        "status / স্ট্যাটাস - সাইটের অবস্থা\n"
        "open / ওপেন - সাইট চালু\n"
        "close / ক্লোজ - সাইট বন্ধ\n"
        "code 1234 / কোড 1234 - অ্যাক্সেস কোড সেট (বাদ দিতে: code off)\n"
        "files / ফাইল - ফোল্ডার ও ফাইলের হিসাব")

@client.on(events.NewMessage())
async def on_msg(event):
    try:
        d, a = await entities()
        chat_id = event.chat_id
        if a and chat_id != a.id: return
        txt = (event.raw_text or "").strip()
        low = txt.lower()
        reply = None
        if low in ("status", "স্ট্যাটাস"):
            d2, _ = await entities()
            n = len(await list_topics()) if d2 else 0
            reply = (f"🌐 সাইট: {'চালু' if state['open'] else 'বন্ধ'}\n"
                     f"🔐 কোড: {state.get('code') or 'নেই'}\n📁 ফোল্ডার: {n}")
        elif low in ("open", "ওপেন"):
            state["open"] = True; save_state(); reply = "✅ সাইট চালু হয়েছে।"
        elif low in ("close", "ক্লোজ"):
            state["open"] = False; save_state(); reply = "⛔ সাইট বন্ধ হয়েছে।"
        elif low.startswith(("code ", "কোড ")):
            v = txt.split(" ", 1)[1].strip()
            if v.lower() in ("off", "নেই", "বাদ"):
                state["code"] = ""; reply = "✅ কোড বাদ দেওয়া হয়েছে।"
            else:
                state["code"] = v; save_state(); reply = f"✅ কোড সেট হয়েছে: {v}"
        elif low in ("files", "ফাইল"):
            d2, _ = await entities()
            if d2:
                ts = await list_topics()
                reply = "📁 ফোল্ডার:\n" + "\n".join(f"• {t[1]} - {t[2]} ফাইল" for t in ts) if ts else "কোনো ফোল্ডার নেই।"
            else: reply = "ড্রাইভ গ্রুপ পাওয়া যায়নি।"
        elif low in ("help", "হেল্প"):
            reply = HELP
        if reply:
            await event.reply(reply)
    except Exception as e:
        try: await event.reply(f"⚠️ ভুল: {e}")
        except Exception: pass

def main():
    threading.Thread(target=lambda: app.run(host="0.0.0.0", port=PORT, threaded=True), daemon=True).start()
    print("web panel starting, PORT", PORT, flush=True)
    client.loop.run_until_complete(start_client())
    client.run_until_disconnected()

async def start_client():
    await client.connect()
    if not await client.is_user_authorized():
        raise SystemExit("TG_SESSION not authorized: make a session with login.py and set TG_SESSION")
    await entities()
    print("telegram connected, drive group:", _drive and _drive.title, flush=True)

if __name__ == "__main__":
    main()
