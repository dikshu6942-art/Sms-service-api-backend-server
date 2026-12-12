import sqlite3
from datetime import datetime
from fastapi import FastAPI, Request, Form, Response
from fastapi.responses import HTMLResponse, RedirectResponse

app = FastAPI()
DB_PATH = "sms.db"
OWNER_PASSWORD = "vanshx6942" # Tera Owner Password

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender TEXT NOT NULL,
            message TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

init_db()

# ================= APIS =================
@app.post("/api/sms")
async def receive_sms(sender: str = Form(...), message: str = Form(...)):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO sms (sender, message, timestamp) VALUES (?, ?, ?)", (sender, message, now))
    conn.commit()
    conn.close()
    return {"status": "ok"}

# ================= UI & CSS =================
CSS_STYLE = """
<style>
    * { margin:0; padding:0; box-sizing:border-box; font-family:'Courier New', monospace; }
    body { background:#000; color:#00ff41; min-height:100vh; padding:15px; display:flex; justify-content:center; }
    .container { width:100%; max-width:900px; display:flex; flex-direction:column; gap:15px; }
    .box { border:1px solid #00ff41; padding:15px; background:rgba(0,10,0,0.85); box-shadow:0 0 15px rgba(0,255,65,0.2); border-radius:5px; }
    h1, h2, h3 { margin-bottom:10px; text-shadow:0 0 5px #00ff41; }
    input { width:100%; padding:12px; background:#000; border:1px solid #00ff41; color:#00ff41; margin-bottom:10px; outline:none; border-radius:3px; }
    button { background:#00ff41; color:#000; border:none; padding:10px 15px; font-weight:bold; cursor:pointer; border-radius:3px; text-transform:uppercase; }
    button:hover { background:#fff; box-shadow:0 0 10px #fff; }
    a { color:#00d4ff; text-decoration:none; font-weight:bold; }
    .header-bar { display:flex; justify-content:space-between; align-items:center; }
    .sms-item { border-bottom:1px solid #00ff4133; padding:10px 0; font-size:14px; }
    .sms-box { border:1px solid #00ff4155; padding:10px; height:500px; overflow-y:auto; background:#000; }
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
    
    html = f"""{CSS_STYLE}
    <div class="container">
        <div class="header-bar box">
            <h1>&gt;_ OWNER_PANEL</h1>
            <a href='/owner/logout' style='color:red; border:1px solid red; padding:5px 10px;'>LOGOUT</a>
        </div>
        
        <div class="box" style="display:flex; flex-direction:column;">
            <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #00ff4155; padding-bottom:10px; margin-bottom:15px;">
                <h3>Live SMS Logs:</h3>
                <button onclick="fetchData()" style="padding:5px 10px; font-size:12px;">REFRESH SMS</button>
            </div>
            <div id="smsBox" class="sms-box">
                Loading SMS...
            </div>
        </div>
    </div>
    <script>
        function fetchData() {{
            // Yahan API route change nahi hoga, server se sab data aayega
            fetch('/api/get_all_sms')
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
            fetchData();
            setInterval(fetchData, 5000);
        }};
    </script>
    """
    return HTMLResponse(html)

# Ye naya API endpoint hai jo bina device key ke saara data dega
@app.get("/api/get_all_sms")
async def get_all_sms():
    conn = sqlite3.connect(DB_PATH)
    sms_rows = conn.execute("SELECT sender, message, timestamp FROM sms ORDER BY id DESC").fetchall()
    conn.close()
    return {"sms": [{"sender": r[0], "message": r[1], "timestamp": r[2]} for r in sms_rows]}

@app.get("/owner/logout")
async def logout():
    resp = RedirectResponse("/owner/login", status_code=302)
    resp.delete_cookie("owner_token")
    return resp
