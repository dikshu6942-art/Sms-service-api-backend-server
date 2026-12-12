import sqlite3
import random
import string
import asyncio
from datetime import datetime
from fastapi import FastAPI, Request, Form, Response
from fastapi.responses import HTMLResponse, RedirectResponse

app = FastAPI()
DB_PATH = "sms.db"
OWNER_PASSWORD = "vanshx6942"

# ================= SERVER KO JAGAYE RAKHNE KA TARIKA =================
@app.on_event("startup")
async def startup_event():
    asyncio.create_task(keep_alive())

async def keep_alive():
    while True:
        await asyncio.sleep(5) # Har 5 second me server active rahega
# ====================================================================

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_key TEXT UNIQUE NOT NULL,
            device_name TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_key TEXT NOT NULL,
            sender TEXT NOT NULL,
            message TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

init_db()

def generate_device_key():
    return "DEV-" + ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

# ================= APIS FOR APK =================
@app.post("/api/register")
async def register_device(device_name: str = Form(...)):
    key = generate_device_key()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO devices (device_key, device_name) VALUES (?, ?)", (key, device_name))
    conn.commit()
    conn.close()
    return {"status": "ok", "device_key": key}

@app.post("/api/sms")
async def receive_sms(device_key: str = Form(...), sender: str = Form(...), message: str = Form(...)):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO sms (device_key, sender, message, timestamp) VALUES (?, ?, ?, ?)", (device_key, sender, message, now))
    conn.commit()
    conn.close()
    return {"status": "ok"}

@app.get("/api/live_data/{device_key}")
async def get_live_data(device_key: str):
    conn = sqlite3.connect(DB_PATH)
    sms_rows = conn.execute("SELECT sender, message, timestamp FROM sms WHERE device_key = ? ORDER BY id DESC", (device_key,)).fetchall()
    conn.close()
    return {
        "sms": [{"sender": r[0], "message": r[1], "timestamp": r[2]} for r in sms_rows]
    }

@app.post("/owner/delete_device")
async def delete_device(response: Response, device_key: str = Form(...)):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM devices WHERE device_key = ?", (device_key,))
    conn.execute("DELETE FROM sms WHERE device_key = ?", (device_key,))
    conn.commit()
    conn.close()
    return RedirectResponse("/owner", status_code=302)

# ================= UI & CSS =================
CSS_STYLE = """
<style>
    * { margin:0; padding:0; box-sizing:border-box; font-family:'Courier New', monospace; }
    body { background:#000; color:#00ff41; min-height:100vh; padding:15px; display:flex; justify-content:center; }
    .container { width:100%; max-width:1100px; display:flex; flex-direction:column; gap:15px; }
    canvas { position:fixed; top:0; left:0; width:100%; height:100%; z-index:-1; opacity:0.15; }
    .box { border:1px solid #00ff41; padding:15px; background:rgba(0,10,0,0.85); box-shadow:0 0 15px rgba(0,255,65,0.2); border-radius:5px; }
    h1, h2, h3 { margin-bottom:10px; text-shadow:0 0 5px #00ff41; }
    input { width:100%; padding:12px; background:#000; border:1px solid #00ff41; color:#00ff41; margin-bottom:10px; outline:none; border-radius:3px; }
    button { background:#00ff41; color:#000; border:none; padding:10px 15px; font-weight:bold; cursor:pointer; border-radius:3px; text-transform:uppercase; }
    button:hover { background:#fff; box-shadow:0 0 10px #fff; }
    a { color:#00d4ff; text-decoration:none; font-weight:bold; }
    .header-bar { display:flex; justify-content:space-between; align-items:center; }
    .sms-item { border-bottom:1px solid #00ff4133; padding:10px 0; font-size:14px; }
    .sms-box { border:1px solid #00ff4155; padding:10px; height:500px; overflow-y:auto; background:#000; }
    .device-grid { display:grid; grid-template-columns:1fr; gap:15px; }
    @media (min-width: 768px) { .device-grid { grid-template-columns:1fr 1fr 1fr; } }
</style>
<canvas id="matrix"></canvas>
<script>
    const canvas = document.getElementById('matrix');
    const ctx = canvas.getContext('2d');
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    const chars = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('');
    const fontSize = 14;
    const columns = canvas.width / fontSize;
    const drops = [];
    for (let x = 0; x < columns; x++) drops[x] = 1;
    function drawMatrix() {
        ctx.fillStyle = 'rgba(0, 0, 0, 0.05)';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.fillStyle = '#00ff41';
        ctx.font = fontSize + 'px monospace';
        for (let i = 0; i < drops.length; i++) {
            const text = chars[Math.floor(Math.random() * chars.length)];
            ctx.fillText(text, i * fontSize, drops[i] * fontSize);
            if (drops[i] * fontSize > canvas.height && Math.random() > 0.975) drops[i] = 0;
            drops[i]++;
        }
    }
    setInterval(drawMatrix, 50);
</script>
"""

# ================= OWNER PANEL =================
@app.get("/owner/login", response_class=HTMLResponse)
async def login_page():
    return HTMLResponse(f"""
    {CSS_STYLE}
    <div class="container" style="justify-content:center; max-width:400px; margin-top:15vh;">
        <div class="box">
            <h2>&gt;_ OWNER_LOGIN</h2>
            <form method='post'>
                <input type='password' name='password' placeholder='Enter Password' required>
                <button type='submit' style="width:100%;">AUTHENTICATE</button>
            </form>
        </div>
    </div>
    """)

@app.post("/owner/login")
async def login_submit(response: Response, password: str = Form(...)):
    if password == OWNER_PASSWORD:
        resp = RedirectResponse("/owner", status_code=302)
        resp.set_cookie("owner_token", OWNER_PASSWORD, httponly=True, max_age=60*60*24*7)
        return resp
    return RedirectResponse("/owner/login", status_code=302)

@app.get("/owner", response_class=HTMLResponse)
async def owner_panel(request: Request):
    if request.cookies.get("owner_token") != OWNER_PASSWORD:
        return RedirectResponse("/owner/login", status_code=302)
    
    conn = sqlite3.connect(DB_PATH)
    devices = conn.execute("SELECT * FROM devices").fetchall()
    conn.close()
    
    html = f"""{CSS_STYLE}
    <div class="container">
        <div class="header-bar box">
            <h1>&gt;_ OWNER_PANEL</h1>
            <a href='/owner/logout' style='color:red; border:1px solid red; padding:5px 10px;'>LOGOUT</a>
        </div>
        <div class="box" style="text-align:center;">
            <h2>TOTAL_DEVICES: <span style="color:#00d4ff;">{len(devices)}</span></h2>
        </div>
        <div class="device-grid">
    """
    for d in devices:
        html += f"""
            <div class="box">
                <h3>📱 {d[2]}</h3>
                <p style="margin-bottom:8px; word-break:break-all;"><b>Key:</b> <code style='color:yellow;'>{d[1]}</code></p>
                <div style="display:flex; gap:10px; margin-top:15px;">
                    <a href='/admin?key={d[1]}' style="flex:1;"><button style="width:100%; background:#00d4ff;">LIVE SMS</button></a>
                    <form action='/owner/delete_device' method='POST' onsubmit="return confirm('Revoke this device?');" style="flex:1;">
                        <input type='hidden' name='device_key' value='{d[1]}'>
                        <button type='submit' style="width:100%; background:red; color:white;">REVOKE</button>
                    </form>
                </div>
            </div>
        """
    html += "</div></div>"
    return HTMLResponse(html)

# ================= ADMIN PANEL =================
@app.get("/admin", response_class=HTMLResponse)
async def admin_panel(key: str = None):
    if not key:
        return HTMLResponse(f"""
        {CSS_STYLE}
        <div class="container" style="justify-content:center; max-width:400px; margin-top:15vh;">
            <div class="box">
                <h2>&gt;_ ADMIN_ACCESS</h2>
                <form>
                    <input name='key' placeholder='Enter Device Key' required>
                    <button type='submit' style="width:100%;">ACCESS DEVICE</button>
                </form>
            </div>
        </div>
        """)
    
    conn = sqlite3.connect(DB_PATH)
    device = conn.execute("SELECT * FROM devices WHERE device_key = ?", (key,)).fetchone()
    conn.close()
    
    if not device:
        return HTMLResponse(f"{CSS_STYLE}<div class='container'><h1 style='color:red;'>INVALID DEVICE KEY!</h1></div>")

    html = f"""{CSS_STYLE}
    <div class="container">
        <div class="header-bar box">
            <h2>&gt;_ ADMIN: {device[2]}</h2>
            <a href='/owner'>[ Back to Owner ]</a>
        </div>
        <div class="box" style="display:flex; flex-direction:column;">
            <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #00ff4155; padding-bottom:10px; margin-bottom:15px;">
                <h3>Live SMS Logs:</h3>
                <button onclick="fetchData('{key}')" style="padding:5px 10px; font-size:12px;">REFRESH SMS</button>
            </div>
            <div id="smsBox" class="sms-box">
                Loading SMS...
            </div>
        </div>
    </div>
    <script>
        function fetchData(deviceKey) {{
            fetch('/api/live_data/' + deviceKey)
            .then(res => res.json())
            .then(data => {{
                const smsBox = document.getElementById('smsBox');
                if (data.sms.length === 0) {{
                    smsBox.innerHTML = "No SMS received yet.";
                }} else {{
                    smsBox.innerHTML = data.sms.map(s => `
                        <div class="sms-item">
                            <b>From:</b> <span style="color:#00d4ff;">${{s.sender}}</span><br>
                            <b>Msg:</b> ${{s.message}}<br>
                            <span style="color:gray; font-size:12px;">[${{s.timestamp}}]</span>
                        </div>
                    `).join('');
                }}
            }}).catch(e => console.log(e));
        }}
        window.onload = () => {{
            fetchData('{key}');
            setInterval(() => fetchData('{key}'), 5000);
        }};
    </script>
    """
    return HTMLResponse(html)
