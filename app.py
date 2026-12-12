import sqlite3
import os
from datetime import datetime
from fastapi import FastAPI, Request, Form, Response
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse

app = FastAPI()
DB_PATH = "sms.db"

OWNER_PASSWORD = "vanshx6942"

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
        "last_update": last[0] if last else "NO_DATA"
    }

@app.get("/health")
async def health_check():
    return {"status": "ok"}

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

@app.get("/api/sms/list")
async def sms_list_api(request: Request):
    if not is_logged_in(request):
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    return {"stats": get_stats(), "sms_list": get_sms_list()}

def is_logged_in(request: Request) -> bool:
    token = request.cookies.get("owner_token")
    return token == OWNER_PASSWORD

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
    return HTMLResponse(LOGIN_HTML.replace("<!--ERROR-->", "<p class='error'>&gt; ACCESS_DENIED: WRONG_PASSWORD</p>"))

@app.get("/owner/logout")
async def logout():
    resp = RedirectResponse("/owner/login", status_code=302)
    resp.delete_cookie("owner_token")
    return resp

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
                <span class="sms-sender">&gt; {sms['sender']}</span>
                <span class="sms-time">[{sms['timestamp']}]</span>
            </div>
            <div class="sms-message">{sms['message']}</div>
        </div>
        """
    if not cards:
        cards = '<div class="empty"><p>&gt; NO_SMS_FOUND ... waiting for incoming data</p></div>'

    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ROOT_ACCESS // SMS_PANEL</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; font-family:'Courier New',Consolas,monospace; }}
body {{
    background:#000;
    color:#00ff41;
    min-height:100vh;
    padding:20px;
    position:relative;
    overflow-x:hidden;
}}
body::before {{
    content:"";
    position:fixed;
    top:0; left:0; right:0; bottom:0;
    background:repeating-linear-gradient(0deg, rgba(0,255,65,0.03) 0px, rgba(0,255,65,0.03) 1px, transparent 1px, transparent 3px);
    pointer-events:none;
    z-index:1;
}}
body::after {{
    content:"";
    position:fixed;
    top:0; left:0; right:0; bottom:0;
    background:radial-gradient(ellipse at center, transparent 0%, rgba(0,0,0,0.45) 100%);
    pointer-events:none;
    z-index:1;
}}
.container {{ max-width:1100px; margin:0 auto; position:relative; z-index:2; }}

.header {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:20px; border-bottom:1px solid #00ff4144; padding-bottom:12px; }}
.header h1 {{
    font-size:22px;
    color:#00ff41;
    text-shadow:0 0 8px #00ff41, 0 0 16px #00ff4166;
    letter-spacing:2px;
    animation:glitch 3s infinite;
}}
@keyframes glitch {{
    0%,90%,100% {{ transform:translate(0); }}
    92% {{ transform:translate(-2px,1px); }}
    94% {{ transform:translate(2px,-1px); }}
    96% {{ transform:translate(-1px,-2px); }}
}}
.blink {{ animation:blink 1s step-end infinite; }}
@keyframes blink {{ 50% {{ opacity:0; }} }}

.logout-btn {{
    background:transparent;
    color:#00ff41;
    padding:6px 14px;
    border:1px solid #00ff41;
    text-decoration:none;
    font-size:12px;
    letter-spacing:1px;
    transition:all .15s;
}}
.logout-btn:hover {{ background:#00ff41; color:#000; box-shadow:0 0 12px #00ff41; }}

.stats-row {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px; margin-bottom:22px; }}
.stat-box {{
    background:rgba(0,20,5,0.7);
    border:1px solid #00ff4155;
    padding:16px 18px;
    position:relative;
    box-shadow:inset 0 0 20px rgba(0,255,65,0.08), 0 0 10px rgba(0,255,65,0.15);
}}
.stat-box::before {{
    content:"";
    position:absolute;
    top:0; left:0;
    width:10px; height:10px;
    border-top:2px solid #00ff41;
    border-left:2px solid #00ff41;
}}
.stat-box::after {{
    content:"";
    position:absolute;
    bottom:0; right:0;
    width:10px; height:10px;
    border-bottom:2px solid #00ff41;
    border-right:2px solid #00ff41;
}}
.stat-box .label {{
    font-size:11px;
    color:#00ff4199;
    letter-spacing:2px;
    margin-bottom:8px;
    text-transform:uppercase;
}}
.stat-box .value {{
    font-size:26px;
    font-weight:bold;
    color:#00ff41;
    text-shadow:0 0 8px #00ff4188;
}}
.stat-box .value.small {{ font-size:13px; color:#00d4ff; text-shadow:0 0 6px #00d4ff88; word-break:break-all; }}

.toolbar {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; }}
.toolbar h2 {{
    font-size:14px;
    color:#00ff4199;
    letter-spacing:2px;
    text-transform:uppercase;
}}
.refresh-btn {{
    background:transparent;
    border:1px solid #00ff41;
    color:#00ff41;
    padding:8px 20px;
    font-size:12px;
    letter-spacing:2px;
    cursor:pointer;
    font-family:inherit;
    transition:all .15s;
    text-transform:uppercase;
}}
.refresh-btn:hover {{ background:#00ff41; color:#000; box-shadow:0 0 14px #00ff41; }}
.refresh-btn:active {{ transform:scale(.97); }}

.sms-list {{ display:flex; flex-direction:column; gap:10px; }}
.sms-card {{
    background:rgba(0,15,4,0.85);
    border-left:3px solid #00ff41;
    border-top:1px solid #00ff4133;
    border-bottom:1px solid #00ff4133;
    padding:14px 16px;
    transition:all .15s;
    position:relative;
}}
.sms-card:hover {{
    background:rgba(0,255,65,0.06);
    box-shadow:0 0 14px #00ff4133;
    transform:translateX(2px);
}}
.sms-header {{ display:flex; justify-content:space-between; margin-bottom:6px; }}
.sms-sender {{ color:#00ff41; font-weight:bold; font-size:13px; text-shadow:0 0 6px #00ff4188; }}
.sms-time {{ color:#00d4ff; font-size:11px; opacity:.8; }}
.sms-message {{ color:#aaffcc; font-size:13px; line-height:1.5; word-break:break-word; }}

.empty {{ text-align:center; padding:50px 20px; color:#00ff4166; }}
.empty p {{ font-size:13px; letter-spacing:1px; }}

.terminal-footer {{
    margin-top:24px;
    padding-top:12px;
    border-top:1px solid #00ff4133;
    font-size:11px;
    color:#00ff4166;
    letter-spacing:1px;
}}
</style>
</head>
<body>
<div class="container">
<div class="header">
<h1>&gt;_ ROOT_ACCESS :: SMS_PANEL <span class="blink">█</span></h1>
<a href="/owner/logout" class="logout-btn">[ LOGOUT ]</a>
</div>
<div class="stats-row" id="statsRow">
<div class="stat-box">
<div class="label">// TOTAL_SMS_RECEIVED</div>
<div class="value" id="totalSms">{stats['total']}</div>
</div>
<div class="stat-box">
<div class="label">// LAST_SERVER_UPDATE</div>
<div class="value small" id="lastUpdate">{stats['last_update']}</div>
</div>
</div>
<div class="toolbar">
<h2>// INCOMING_MESSAGES</h2>
<button class="refresh-btn" onclick="refreshSms()">&gt; REFRESH_SMS</button>
</div>
<div class="sms-list" id="smsList">{cards}</div>
<div class="terminal-footer">&gt; connection_secure ... session_active ... monitoring_in_progress <span class="blink">_</span></div>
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
            list.innerHTML = '<div class="empty"><p>&gt; NO_SMS_FOUND ... waiting for incoming data</p></div>';
        }} else {{
            list.innerHTML = data.sms_list.map(s => `
                <div class="sms-card">
                    <div class="sms-header">
                        <span class="sms-sender">&gt; ${{s.sender}}</span>
                        <span class="sms-time">[${{s.timestamp}}]</span>
                    </div>
                    <div class="sms-message">${{s.message}}</div>
                </div>
            `).join('');
        }}
    }} catch(e) {{ alert('REFRESH_FAIL: ' + e); }}
}}
</script>
</body>
</html>
    """
    return HTMLResponse(html)

@app.get("/", response_class=HTMLResponse)
async def home():
    return HTMLResponse("<body style='background:#000;color:#00ff41;font-family:monospace;padding:40px;'><h2>&gt;_ SMS_SERVER :: ONLINE</h2><p><a href='/owner' style='color:#00d4ff;'>&gt; ENTER_OWNER_PANEL</a></p></body>")

LOGIN_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ACCESS_TERMINAL</title>
<style>
* { margin:0; padding:0; box-sizing:border-box; font-family:'Courier New',Consolas,monospace; }
body {
    background:#000;
    color:#00ff41;
    min-height:100vh;
    display:flex;
    align-items:center;
    justify-content:center;
    padding:20px;
    position:relative;
}
body::before {
    content:"";
    position:fixed;
    top:0; left:0; right:0; bottom:0;
    background:repeating-linear-gradient(0deg, rgba(0,255,65,0.04) 0px, rgba(0,255,65,0.04) 1px, transparent 1px, transparent 3px);
    pointer-events:none;
}
.login-box {
    background:rgba(0,15,4,0.9);
    border:1px solid #00ff41;
    padding:36px 28px;
    width:100%;
    max-width:380px;
    box-shadow:0 0 30px rgba(0,255,65,0.25), inset 0 0 30px rgba(0,255,65,0.05);
    position:relative;
}
.login-box::before {
    content:"> SECURE_TERMINAL_v3.1";
    position:absolute;
    top:-10px;
    left:16px;
    background:#000;
    padding:0 8px;
    font-size:11px;
    color:#00ff4199;
    letter-spacing:1px;
}
.login-box h1 {
    font-size:18px;
    margin-bottom:6px;
    letter-spacing:2px;
    text-shadow:0 0 8px #00ff41;
}
.login-box p.sub {
    color:#00ff4177;
    font-size:11px;
    margin-bottom:24px;
    letter-spacing:1px;
}
.login-box label {
    display:block;
    font-size:11px;
    color:#00ff4199;
    margin-bottom:6px;
    letter-spacing:1px;
}
.login-box input {
    width:100%;
    padding:11px 14px;
    border:1px solid #00ff4155;
    background:#000;
    color:#00ff41;
    font-size:14px;
    font-family:inherit;
    margin-bottom:16px;
    outline:none;
    letter-spacing:1px;
}
.login-box input:focus {
    border-color:#00ff41;
    box-shadow:0 0 10px #00ff4155;
}
.login-box button {
    width:100%;
    padding:12px;
    border:1px solid #00ff41;
    background:transparent;
    color:#00ff41;
    font-size:13px;
    font-family:inherit;
    letter-spacing:2px;
    cursor:pointer;
    transition:all .15s;
}
.login-box button:hover {
    background:#00ff41;
    color:#000;
    box-shadow:0 0 16px #00ff41;
}
.error {
    color:#ff2a2a;
    font-size:12px;
    margin-bottom:14px;
    letter-spacing:1px;
    text-shadow:0 0 6px #ff2a2a88;
}
</style>
</head>
<body>
<div class="login-box">
<h1>&gt;_ ACCESS_TERMINAL</h1>
<p class="sub">// AUTHORIZATION_REQUIRED</p>
<!--ERROR-->
<form method="post" action="/owner/login">
<label>&gt; ENTER_PASSWORD:</label>
<input type="password" name="password" placeholder="••••••••" required autofocus>
<button type="submit">&gt; AUTHENTICATE</button>
</form>
</div>
</body>
</html>
"""
