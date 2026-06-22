# loveapp.py — Мини-приложение для Руслана и Дарьи
import asyncio, logging, sqlite3, random, threading
from datetime import datetime, date
from aiogram import Bot, Dispatcher, Router, types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, WebAppInfo, BotCommand, MenuButtonWebApp
from aiogram.filters import CommandStart
from aiogram.fsm.storage.memory import MemoryStorage
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from flask import Flask, request, jsonify
from flask_cors import CORS

# ==================== КОНФИГ ====================
BOT_TOKEN = "8941872667:AAFlTRZwEWOnTG5amhqpdkbWt0b6_8bVTlE"
WEBAPP_URL = "https://juice-exceeding-smolder.ngrok-free.dev"
NAME_1, NAME_2 = "Руслан", "Дарья"
TIMEZONE = "Asia/Tashkent"
DB_PATH = "loveapp.db"
ENTRIES_PER_LEVEL = 7
HEART_STAGES = {0:"🤍",1:"🩷",2:"❤️",3:"💗",4:"💝",5:"💖",6:"💕",7:"💞",8:"💓",9:"💘",10:"💟",11:"❣️",12:"🔥"}

# ==================== БАЗА ДАННЫХ ====================
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, name TEXT, partner_id INTEGER, is_activated INTEGER DEFAULT 0)")
    c.execute("CREATE TABLE IF NOT EXISTS together_counter (id INTEGER PRIMARY KEY CHECK(id=1), start_date TEXT)")
    c.execute("INSERT OR IGNORE INTO together_counter (id) VALUES (1)")
    c.execute("CREATE TABLE IF NOT EXISTS heart (id INTEGER PRIMARY KEY CHECK(id=1), level INTEGER DEFAULT 0, entries_count INTEGER DEFAULT 0)")
    c.execute("INSERT OR IGNORE INTO heart (id) VALUES (1)")
    c.execute("CREATE TABLE IF NOT EXISTS daily_log (date TEXT PRIMARY KEY, ruslan INTEGER DEFAULT 0, daria INTEGER DEFAULT 0)")
    c.execute("CREATE TABLE IF NOT EXISTS compliments (id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT, created_date TEXT, shown INTEGER DEFAULT 0)")
    c.execute("CREATE TABLE IF NOT EXISTS love_messages (id INTEGER PRIMARY KEY AUTOINCREMENT, from_id INTEGER, to_id INTEGER, text TEXT, is_read INTEGER DEFAULT 0, created_at TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS wheel_items (id INTEGER PRIMARY KEY AUTOINCREMENT, image_url TEXT, caption TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS achievements (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, desc TEXT, emoji TEXT, unlocked INTEGER DEFAULT 0, unlocked_date TEXT)")
    conn.commit()
    conn.close()
    init_data()

def init_data():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM compliments")
    if c.fetchone()[0] == 0:
        for t in ["Я тебя люблю 💕","Ты прекрасна 🌸","Твои зелёные глазки — моё счастье 💚"]:
            c.execute("INSERT INTO compliments (text,created_date) VALUES (?,date('now'))",(t,))
    c.execute("SELECT COUNT(*) FROM wheel_items")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO wheel_items (image_url,caption) VALUES (?,?)",
            ("https://i.pinimg.com/736x/e5/f8/0e/e5f80e174ad5428c681a9d368c4e95b4.jpg","Когда зашла в бот 😍"))
    for n,d,e in [("Первое касание","Оба зашли в бот","🤝"),("Неделя любви","7 дней стрика","📅"),
        ("Месяц вместе","30 дней","🌙"),("100 дней","Сотня!","💯"),("Сердце огня","Макс. сердце","🔥"),
        ("Колесо удачи","Первое вращение","🎰"),("Тайный сундук","Первый сундук","🎁")]:
        c.execute("INSERT OR IGNORE INTO achievements (name,desc,emoji) VALUES (?,?,?)",(n,d,e))
    conn.commit()
    conn.close()

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def get_together_days():
    conn = get_db()
    r = conn.execute("SELECT start_date FROM together_counter WHERE id=1").fetchone()
    conn.close()
    if r and r["start_date"]:
        return (date.today() - datetime.strptime(r["start_date"],"%Y-%m-%d").date()).days
    return 0

# ==================== FLASK ====================
webapp = Flask(__name__)
CORS(webapp)

@webapp.route("/")
def index():
    return HTML

@webapp.route("/api/heart")
def api_heart():
    conn = get_db()
    h = conn.execute("SELECT * FROM heart WHERE id=1").fetchone()
    days = get_together_days()
    conn.close()
    return jsonify({"level":h["level"],"emoji":HEART_STAGES.get(min(h["level"],12),"🤍"),"days":days})

@webapp.route("/api/compliment")
def api_compliment():
    conn = get_db()
    c = conn.execute("SELECT * FROM compliments WHERE created_date=? ORDER BY id DESC LIMIT 1",(str(date.today()),)).fetchone()
    conn.close()
    return jsonify({"text":c["text"] if c else "Комплимент ещё не написан 💌"})

@webapp.route("/api/achievements")
def api_achievements():
    conn = get_db()
    a = conn.execute("SELECT * FROM achievements").fetchall()
    conn.close()
    return jsonify([dict(r) for r in a])

@webapp.route("/api/wheel")
def api_wheel():
    conn = get_db()
    items = conn.execute("SELECT * FROM wheel_items").fetchall()
    conn.close()
    if items:
        i = random.choice(items)
        return jsonify({"image_url":i["image_url"],"caption":i["caption"]})
    return jsonify({"image_url":"","caption":"Пусто"})

@webapp.route("/api/messages/<int:uid>")
def api_messages(uid):
    conn = get_db()
    ms = conn.execute("SELECT * FROM love_messages WHERE to_id=? AND is_read=0 ORDER BY created_at DESC",(uid,)).fetchall()
    conn.close()
    return jsonify([dict(m) for m in ms])

@webapp.route("/api/send", methods=["POST"])
def api_send():
    d = request.json
    conn = get_db()
    conn.execute("INSERT INTO love_messages (from_id,to_id,text,created_at) VALUES (?,?,?,?)",
        (d["from_id"],d["to_id"],d["text"],datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return jsonify({"ok":True})

# ==================== HTML ====================
HTML = """<!DOCTYPE html><html lang="ru"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no"><title>💕 Мы</title><script src="https://telegram.org/js/telegram-web-app.js"></script><style>
:root{--bg:#1a0a0a;--card:#2d1111;--pink:#ff4d6d;--gold:#ffd700;--text:#fff;--sub:#ccc}
*{margin:0;padding:0;box-sizing:border-box}
body{background:var(--bg);color:var(--text);font-family:-apple-system,sans-serif;height:100vh;display:flex;flex-direction:column;overflow:hidden;user-select:none}
.content{flex:1;overflow-y:auto;padding:20px 20px 90px}
.heart{font-size:80px;text-align:center;animation:pulse 1.5s infinite}
@keyframes pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.15)}}
.heart-name{text-align:center;color:var(--pink);font-weight:bold;margin:5px 0;font-size:16px}
.days{text-align:center;font-size:30px;font-weight:bold;color:var(--gold);margin:5px 0}
.days-label{text-align:center;color:var(--sub);font-size:13px}
.card{background:var(--card);border-radius:20px;padding:18px;margin:12px 0;border:1px solid rgba(255,77,109,.3)}
.card-label{color:var(--pink);font-size:11px;letter-spacing:2px;text-transform:uppercase;margin-bottom:6px}
.card-text{font-size:17px;font-style:italic;line-height:1.4}
.btn{display:block;width:100%;padding:16px;border-radius:16px;border:none;font-size:16px;font-weight:bold;cursor:pointer;margin:8px 0;color:#fff;transition:.2s}
.btn:active{transform:scale(.97)}
.btn-comp{background:linear-gradient(135deg,#c44dff,#9b59b6)}
.btn-hello{background:linear-gradient(135deg,#ff4d6d,#ff758f)}
.btn-spin{background:linear-gradient(135deg,#ffd700,#ffaa00);color:#000;font-size:20px;padding:20px}
.bottom-nav{position:fixed;bottom:0;left:0;right:0;background:var(--card);display:flex;justify-content:space-around;padding:10px 5px 25px;border-top:1px solid rgba(255,255,255,.1);z-index:100}
.nav-item{display:flex;flex-direction:column;align-items:center;gap:3px;cursor:pointer;padding:8px 10px;border-radius:12px;color:var(--sub);font-size:10px;border:none;background:none}
.nav-item.active{color:var(--pink);background:rgba(255,77,109,.15)}
.nav-emoji{font-size:22px}
.page{display:none}
.page.active{display:block}
.ach-card{background:var(--card);border-radius:15px;padding:14px;margin:8px 0;display:flex;align-items:center;gap:12px}
.ach-emoji{font-size:32px}
.ach-info{flex:1}
.ach-name{font-weight:bold;font-size:15px}
.ach-desc{font-size:12px;color:var(--sub)}
.locked{opacity:.4}
.msg-card{background:var(--card);border-radius:15px;padding:14px;margin:8px 0;border-left:3px solid var(--pink)}
.msg-from{font-size:11px;color:var(--pink);margin-bottom:4px}
.msg-text{font-size:15px;line-height:1.4}
.input-row{display:flex;gap:8px;margin:10px 0}
.input-row input{flex:1;padding:14px;border-radius:15px;border:none;background:var(--card);color:#fff;font-size:14px}
.input-row button{padding:14px 18px;border-radius:15px;border:none;background:var(--pink);color:#fff;font-weight:bold;cursor:pointer}
.wheel-result{text-align:center;padding:15px}
.wheel-result img{max-width:180px;border-radius:15px;margin:10px 0}
</style></head><body>
<div class="content" id="content">
<div class="page active" id="page-home">
<div class="heart" id="he">🤍</div><div class="heart-name" id="hn">Зарождение</div><div class="days" id="dc">0</div><div class="days-label">дней вместе</div>
<button class="btn btn-comp" onclick="showComp()">💌 Показать комплимент</button><div id="ca"></div>
<button class="btn btn-hello" onclick="sendHello()">💫 Передать привет</button></div>
<div class="page" id="page-messages"><h3>💬 Послания</h3><div class="input-row"><input id="mi" placeholder="Тёплое слово..."><button onclick="sendMsg()">📩</button></div><div id="ml"></div></div>
<div class="page" id="page-chests"><h3>🎁 Сундуки</h3><p style="color:var(--sub);text-align:center;margin-top:20px">Открываются за дни стрика!<br>Заходите каждый день 💕</p></div>
<div class="page" id="page-wheel"><h3>🎡 Колесо</h3><button class="btn btn-spin" onclick="spin()">🎰 КРУТИТЬ</button><div id="wr"></div></div>
<div class="page" id="page-ach"><h3>⭐ Ачивки</h3><div id="al"></div></div>
</div>
<div class="bottom-nav">
<button class="nav-item active" onclick="pg('messages')"><span class="nav-emoji">💬</span>Послания</button>
<button class="nav-item" onclick="pg('chests')"><span class="nav-emoji">🎁</span>Сундуки</button>
<button class="nav-item" onclick="pg('home')"><span class="nav-emoji">🏠</span>Главная</button>
<button class="nav-item" onclick="pg('wheel')"><span class="nav-emoji">🎡</span>Колесо</button>
<button class="nav-item" onclick="pg('ach')"><span class="nav-emoji">⭐</span>Ачивки</button>
</div>
<script>
const tg=Telegram.WebApp;tg.ready();tg.expand();
function pg(p){document.querySelectorAll('.page').forEach(x=>x.classList.remove('active'));document.getElementById('page-'+p).classList.add('active');document.querySelectorAll('.nav-item').forEach(b=>b.classList.remove('active'));event.target.closest('.nav-item').classList.add('active');if(p=='ach')loadAch();if(p=='messages')loadMsg()}
async function loadHeart(){let r=await fetch('/api/heart');let d=await r.json();document.getElementById('he').textContent=d.emoji;document.getElementById('dc').textContent=d.days;let n=['🤍Зарождение','🩷Искра','❤️Горячее','💗В такт','💝С бантом','💖Искрящееся','💕Два','💞Вращаются','💓Пульс','💘Стрела','💟Орнамент','❣️Восклицание','🔥Вечный огонь'];document.getElementById('hn').textContent=n[Math.min(d.level,12)]||'Любовь'}
async function showComp(){let r=await fetch('/api/compliment');let d=await r.json();document.getElementById('ca').innerHTML='<div class="card"><div class="card-label">Сегодня</div><div class="card-text">«'+d.text+'»</div></div>'}
function sendHello(){tg.HapticFeedback.notificationOccurred('success');tg.showAlert('Привет передан! 💫')}
async function sendMsg(){let t=document.getElementById('mi').value.trim();if(!t)return;let u=tg.initDataUnsafe?.user;if(!u)return;await fetch('/api/send',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({from_id:u.id,to_id:0,text:t})});document.getElementById('mi').value='';tg.HapticFeedback.notificationOccurred('success');tg.showAlert('Отправлено!')}
async function loadMsg(){let u=tg.initDataUnsafe?.user;if(!u)return;let r=await fetch('/api/messages/'+u.id);let m=await r.json();let h=m.map(x=>'<div class="msg-card"><div class="msg-from">💌</div><div class="msg-text">'+x.text+'</div></div>').join('');document.getElementById('ml').innerHTML=h||'<p style="color:var(--sub);text-align:center;margin-top:20px">Нет новых посланий 😌</p>'}
async function spin(){let r=await fetch('/api/wheel');let d=await r.json();let h='<div class="wheel-result"><h4>🎰 Выпало!</h4>';if(d.image_url)h+='<img src="'+d.image_url+'">';h+='<p>'+d.caption+'</p></div>';document.getElementById('wr').innerHTML=h;tg.HapticFeedback.notificationOccurred('success')}
async function loadAch(){let r=await fetch('/api/achievements');let a=await r.json();let h=a.map(x=>x.unlocked?'<div class="ach-card"><div class="ach-emoji">'+x.emoji+'</div><div class="ach-info"><div class="ach-name">'+x.name+'</div><div class="ach-desc">'+x.desc+'</div></div></div>':'<div class="ach-card locked"><div class="ach-emoji">🔒</div><div class="ach-info"><div class="ach-name">???'+'</div><div class="ach-desc">Заходите каждый день</div></div></div>').join('');document.getElementById('al').innerHTML=h}
loadHeart();setInterval(loadHeart,30000);
</script></body></html>"""

# ==================== БОТ ====================
router = Router()

@router.message(CommandStart())
async def start_cmd(message: types.Message):
    await message.answer(
        f"💕 Добро пожаловать, {NAME_1} и {NAME_2}!\n\nНажмите кнопку чтобы открыть ваше приложение:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="💕 Открыть приложение", web_app=WebAppInfo(url=WEBAPP_URL))]],
            resize_keyboard=True, is_persistent=True
        )
    )

async def main():
    logging.basicConfig(level=logging.INFO)
    init_db()
    threading.Thread(target=lambda: webapp.run(host="0.0.0.0",port=5000,debug=False),daemon=True).start()
    bot=Bot(token=BOT_TOKEN)
    dp=Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    await bot.set_my_commands([BotCommand(command="start",description="Открыть")])
    await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="💕 Приложение",web_app=WebAppInfo(url=WEBAPP_URL)))
    scheduler=AsyncIOScheduler(timezone=TIMEZONE)
    scheduler.add_job(lambda:None,"cron",hour=10,minute=30)
    scheduler.start()
    print("="*40)
    print("💕 БОТ ЗАПУЩЕН!")
    print("Приложение: "+WEBAPP_URL)
    print("="*40)
    await dp.start_polling(bot, timeout=60, relax=1.0)

if __name__=="__main__":
    asyncio.run(main())