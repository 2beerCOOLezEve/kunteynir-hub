from fastapi import FastAPI, UploadFile, File, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os, shutil, yt_dlp, psutil, time, sqlite3, json

app = FastAPI()
os.makedirs('music', exist_ok=True)
app.mount('/files', StaticFiles(directory='music'), name='files')
EXTS = ('.mp3', '.wav', '.ogg', '.m4a', '.mp4', '.webm', '.opus', '.aac')

# База данных SQLite для ICQ-чата
db = sqlite3.connect('icq.db', check_same_thread=False)
db.execute('CREATE TABLE IF NOT EXISTS msgs (id INTEGER PRIMARY KEY AUTOINCREMENT, user TEXT, text TEXT, ts TEXT)')
db.commit()

class LinkItem(BaseModel):
    url: str

class RoomManager:
    def __init__(self):
        self.clients: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.clients.append(ws)
        await self.broadcast({'type': 'online', 'count': len(self.clients)})

    def disconnect(self, ws: WebSocket):
        if ws in self.clients:
            self.clients.remove(ws)

    async def broadcast(self, data: dict):
        dead = []
        for c in self.clients:
            try:
                await c.send_text(json.dumps(data, ensure_ascii=False))
            except:
                dead.append(c)
        for d in dead:
            self.disconnect(d)

room = RoomManager()

@app.get('/')
def index():
    return FileResponse('index.html')

@app.get('/api/tracks')
def get_tracks():
    return sorted([f for f in os.listdir('music') if f.lower().endswith(EXTS)])

@app.delete('/api/tracks/{name}')
def delete_track(name: str):
    safe = os.path.basename(name)
    path = os.path.join('music', safe)
    if os.path.isfile(path):
        os.remove(path)
        return {'status': 'deleted'}
    return {'status': 'not_found'}

@app.post('/api/upload')
async def upload_tracks(files: list[UploadFile] = File(...)):
    saved = 0
    for f in files:
        if f.filename.lower().endswith(EXTS):
            safe_name = os.path.basename(f.filename)
            with open(os.path.join('music', safe_name), 'wb') as out:
                shutil.copyfileobj(f.file, out)
            saved += 1
    if saved > 0:
        await room.broadcast({'type': 'reload_tracks'})
    return {'uploaded': saved}

@app.post('/api/download')
async def download_track(item: LinkItem):
    ydl_opts = {
        'format': 'bestaudio[ext=m4a]/bestaudio/best',
        'outtmpl': 'music/%(title)s.%(ext)s',
        'noplaylist': True,
        'windowsfilenames': True,
        'socket_timeout': 15,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([item.url.strip()])
        await room.broadcast({'type': 'reload_tracks'})
        return {'status': 'ok'}
    except Exception as e:
        return {'status': 'error', 'detail': str(e)}

@app.get('/api/sys')
def sys_info():
    ram = psutil.virtual_memory()
    disk = psutil.disk_usage('C:\\')
    up_mins = int((time.time() - psutil.boot_time()) // 60)
    return {
        'cpu': psutil.cpu_percent(interval=None),
        'ram_pct': ram.percent,
        'ram_used': round(ram.used / (1024**3), 1),
        'ram_total': round(ram.total / (1024**3), 1),
        'disk_free': round(disk.free / (1024**3), 1),
        'uptime': f'{up_mins // 60}ч {up_mins % 60}м'
    }

@app.post('/api/timer/{mins}')
def set_timer(mins: int):
    if mins <= 0:
        os.system('shutdown /a')
        return {'msg': 'Таймер выключения отменён'}
    os.system(f'shutdown /s /t {mins * 60}')
    return {'msg': f'ПК выключится через {mins} мин'}

@app.websocket('/ws')
async def websocket_endpoint(ws: WebSocket):
    await room.connect(ws)
    rows = db.execute('SELECT user, text, ts FROM msgs ORDER BY id DESC LIMIT 30').fetchall()[::-1]
    await ws.send_text(json.dumps({'type': 'history', 'msgs': [{'user': r[0], 'text': r[1], 'ts': r[2]} for r in rows]}, ensure_ascii=False))
    try:
        while True:
            raw = await ws.receive_text()
            msg = json.loads(raw)
            if msg.get('type') == 'chat':
                u = str(msg.get('user', 'Anon'))[:20]
                t = str(msg.get('text', ''))[:300]
                ts = time.strftime('%H:%M')
                if t.strip():
                    db.execute('INSERT INTO msgs (user, text, ts) VALUES (?, ?, ?)', (u, t, ts))
                    db.commit()
                    await room.broadcast({'type': 'chat', 'user': u, 'text': t, 'ts': ts})
            elif msg.get('type') == 'sync':
                await room.broadcast(msg)
    except WebSocketDisconnect:
        room.disconnect(ws)
        await room.broadcast({'type': 'online', 'count': len(room.clients)})
@app.delete('/api/chat')
async def clear_chat():
    db.execute('DELETE FROM msgs')
    db.commit()
    await room.broadcast({'type': 'history', 'msgs': []})
    return {'status': 'cleared'}
