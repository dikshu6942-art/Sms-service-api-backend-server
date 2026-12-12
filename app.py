import sqlite3
import os
from datetime import datetime
from fastapi import FastAPI, Request, Form, Response
from fastapi.responses import HTMLResponse, RedirectResponse

app = FastAPI()
DB_PATH = "sms.db"

OWNER_PASSWORD = "vanshx6942"  # apna password yahan

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender TEXT NOT NULL,
            message TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

init_db()

def get_sms_list():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM sms ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_stats():
    conn = sqlite3.connect(DB_PATH)
    total = conn.execute("SELECT COUNT(*) FROM sms").fetchone()[0]
    last = conn.execute("SELECT created_at FROM sms ORDER BY id DESC LIMIT 1").fetchone()
    conn.close()
    return {
        "total": total,
        "last_update": last[0] if last else "Koi SMS nahi aaya"
    }

# ========== SMS RECEIVE API ==========
@app.post("/api/sms")
async def receive_sms(sender: str = Form(...), message: str = Form(...)):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO sms (sender, message, timestamp) VALUES (?, ?, ?)",
        (sender, message, now)
    )
    conn.commit()
    conn.close()
    return {"status": "ok"}

# ========== JSON API for refresh ==========
@app.get("/api/sms/list")
async def sms_list_api(request: Request):
    if not is_logged_in(request):
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    return {"stats": get_stats(), "sms_list": get_sms_list()}

# ========== AUTH HELPERS ==========
def is_logged_in(request: Request) -> bool:
    token = request.cookies.get("owner_token")
    return token == OWNER_PASSWORD

# ========== LOGIN PAGE ==========
@app.get("/owner/login", response_class=HTMLResponse)
async def login_page(request: Request):
    if is_logged_in(request):
        return RedirectResponse("/owner", status_code=302)
    return HTMLResponse(LOGIN_HTML)

@app.post("/owner/login")
async def login_submit(response: Response, password: str = Form(...)):
    if password == OWNER_PASSWORD:
        resp = RedirectResponse("/owner", status_code=302)
        resp.set_cookie("owner_token", OWNER_PASSWORD, httponly=True, max_age=60*60*24*7)
        return resp
    return HTMLResponse(LOGIN_HTML.replace("<!--ERROR-->", "<p class='error'>Galat password! Dobara try karo.</p>"))

@app.get("/owner/logout")
async def logout():
    resp = RedirectResponse("/owner/login", status_code=302)
    resp.delete_cookie("owner_token")
    return resp

# ========== OWNER PANEL ==========
@app.get("/owner", response_class=HTMLResponse)
async def owner_panel(request: Request):
    if not is_logged_in(request):
        return RedirectResponse("/owner/login", status_code=302)

    stats = get_stats()
    sms_list = get_sms_list()

    cards = ""
    for sms in sms_list:
        cards += f"""
        <div class="sms-card">
            <div class="sms-header">
                <span class="sms-sender">{sms['sender']}</span>
                <span class="sms-time">{sms['timestamp']}</span>
            </div>
            <div class="sms-message">{sms['message']}</div>
        </div>
        """
    if not cards:
        cards = '<div class="empty"><p>Abhi tak koi SMS nahi aaya.</p></div>'

    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SMS Owner Panel</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; font-family:'Segoe UI',Arial,sans-serif; }}
body {{ background:#0a0e27; color:#e0e0e0; min-height:100vh; padding:20px; }}
.container {{ max-width:1100px; margin:0 auto; }}
.header {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:25px; }}
.header h1 {{ font-size:24px; background:linear-gradient(90deg,#00d4ff,#7b2ff7); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }}
.logout-btn {{ background:#252b4a; color:#e0e0e0; padding:8px 16px; border-radius:20px; text-decoration:none; font-size:13px; border:1px solid #2a3155; }}
.logout-btn:hover {{ background:#2a3155; }}
.stats-row {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:15px; margin-bottom:25px; }}
.stat-box {{ background:linear-gradient(135deg,#1a1f3a,#252b4a); border:1px solid #2a3155; border-radius:14px; padding:20px; text-align:center; }}
.stat-box .label {{ font-size:12px; color:#8890b5; text-transform:uppercase; letter-spacing:1px; margin-bottom:8px; }}
.stat-box .value {{ font-size:28px; font-weight:700; color:#00d4ff; }}
.stat-box .value.small {{ font-size:14px; color:#7b2ff7; word-break:break-all; }}
.toolbar {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:15px; }}
.toolbar h2 {{ font-size:18px; color:#8890b5; }}
.refresh-btn {{ background:linear-gradient(90deg,#00d4ff,#7b2ff7); border:none; color:#fff; padding:10px 24px; border-radius:25px; font-size:14px; font-weight:600; cursor:pointer; transition:opacity .2s; }}
.refresh-btn:hover {{ opacity:.85; }}
.refresh-btn:active {{ transform:scale(.97); }}
.sms-list {{ display:flex; flex-direction:column; gap:12px; }}
.sms-card {{ background:#151a30; border:1px solid #252b4a; border-radius:12px; padding:16px; transition:border-color .2s; }}
.sms-card:hover {{ border-color:#00d4ff44; }}
.sms-header {{ display:flex; justify-content:space-between; margin-bottom:8px; }}
.sms-sender {{ color:#00d4ff; font-weight:600; font-size:14px; }}
.sms-time {{ color:#5a6080; font-size:12px; }}
.sms-message {{ color:#c0c5e0; font-size:14px; line-height:1.5; }}
.empty {{ text-align:center; padding:60px 20px; color:#5a6080; }}
.empty p {{ font-size:16px; }}
</style>
</head>
<body>
<div class="container">
<div class="header">
<h1>📨 SMS Owner Panel</h1>
<a href="/owner/logout" class="logout-btn">Logout</a>
</div>
<div class="stats-row" id="statsRow">
<div class="stat-box"><div class="label">Total SMS Received</div><div class="value" id="totalSms">{stats['total']}</div></div>
<div class="stat-box"><div class="label">Last Server Update</div><div class="value small" id="lastUpdate">{stats['last_update']}</div></div>
</div>
<div class="toolbar">
<h2>📋 Saare SMS</h2>
<button class="refresh-btn" onclick="refreshSms()">🔄 Refresh SMS</button>
</div>
<div class="sms-list" id="smsList">{cards}</div>
</div>
<script>
async function refreshSms() {{
    try {{
        const res = await fetch('/api/sms/list');
        if (res.status === 401) {{ window.location.href = '/owner/login'; return; }}
        const data = await res.json();
        document.getElementById('totalSms').textContent = data.stats.total;
        document.getElementById('lastUpdate').textContent = data.stats.last_update;
        const list = document.getElementById('smsList');
        if (data.sms_list.length === 0) {{
            list.innerHTML = '<div class="empty"><p>Abhi tak koi SMS nahi aaya.</p></div>';
        }} else {{
            list.innerHTML = data.sms_list.map(s => `
                <div class="sms-card">
                    <div class="sms-header">
                        <span class="sms-sender">${{s.sender}}</span>
                        <span class="sms-time">${{s.timestamp}}</span>
                    </div>
                    <div class="sms-message">${{s.message}}</div>
                </div>
            `).join('');
        }}
    }} catch(e) {{ alert('Refresh fail: ' + e); }}
}}
</script>
</body>
</html>
    """
    return HTMLResponse(html)

@app.get("/", response_class=HTMLResponse)
async def home():
    return HTMLResponse("<h2>SMS Server chal raha hai. <a href='/owner'>Owner Panel</a></h2>")

# ========== LOGIN PAGE HTML ==========
LOGIN_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Owner Login</title>
<style>
* { margin:0; padding:0; box-sizing:border-box; font-family:'Segoe UI',Arial,sans-serif; }
body { background:#0a0e27; color:#e0e0e0; min-height:100vh; display:flex; align-items:center; justify-content:center; padding:20px; }
.login-box { background:linear-gradient(135deg,#1a1f3a,#252b4a); border:1px solid #2a3155; border-radius:18px; padding:40px 30px; width:100%; max-width:360px; text-align:center; }
.login-box h1 { font-size:22px; margin-bottom:8px; background:linear-gradient(90deg,#00d4ff,#7b2ff7); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
.login-box p.sub { color:#8890b5; font-size:13px; margin-bottom:25px; }
.login-box input { width:100%; padding:12px 16px; border-radius:10px; border:1px solid #2a3155; background:#0f1428; color:#e0e0e0; font-size:14px; margin-bottom:15px; outline:none; }
.login-box input:focus { border-color:#00d4ff; }
.login-box button { width:100%; padding:12px; border-radius:10px; border:none; background:linear-gradient(90deg,#00d4ff,#7b2ff7); color:#fff; font-size:15px; font-weight:600; cursor:pointer; }
.login-box button:hover { opacity:.9; }
.error { color:#ff5a5a; font-size:13px; margin-bottom:12px; }
</style>
</head>
<body>
<div class="login-box">
<h1>🔐 Owner Login</h1>
<p class="sub">Password daalo panel kholne ke liye</p>
<!--ERROR-->
<form method="post" action="/owner/login">
<input type="password" name="password" placeholder="Password" required autofocus>
<button type="submit">Login</button>
</form>
</div>
</body>
</html>
"""
