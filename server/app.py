import os, sqlite3, secrets, hashlib, hmac, base64, json, time, random
from datetime import datetime, timezone
from typing import Optional
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field

DB_PATH = os.environ.get("IOT_DB", "invernadero.db")
SECRET = os.environ.get("IOT_SECRET")
if not SECRET:
    # Demo secret. Set IOT_SECRET to a long random value for a persistent deployment.
    SECRET = secrets.token_urlsafe(48)

app = FastAPI(title="Invernadero IoT API", version="1.0.0")

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            salt TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS events(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            temperature REAL NOT NULL,
            air_humidity REAL NOT NULL,
            soil_humidity REAL NOT NULL,
            pump_on INTEGER NOT NULL,
            mode TEXT NOT NULL,
            event_type TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS settings(
            id INTEGER PRIMARY KEY CHECK(id=1),
            mode TEXT NOT NULL,
            manual_on INTEGER NOT NULL
        )""")
        con.execute("INSERT OR IGNORE INTO settings(id,mode,manual_on) VALUES(1,'AUTO',0)")

init_db()

def now():
    return datetime.now(timezone.utc).isoformat()

def password_digest(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 310_000)

def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")

def make_token(username: str) -> str:
    payload = {"sub": username, "exp": int(time.time()) + 60 * 60 * 8}
    body = b64(json.dumps(payload, separators=(",", ":")).encode())
    sig = b64(hmac.new(SECRET.encode(), body.encode(), hashlib.sha256).digest())
    return body + "." + sig

def verify_token(token: str) -> str:
    try:
        body, signature = token.split(".", 1)
        expected = b64(hmac.new(SECRET.encode(), body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            raise ValueError()
        payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        if payload["exp"] < int(time.time()):
            raise ValueError()
        return payload["sub"]
    except Exception:
        raise HTTPException(status_code=401, detail="Token inválido o expirado")

def current_user(authorization: Optional[str]):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Se requiere autenticación")
    return verify_token(authorization[7:])

class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=128)

class IrrigationCommand(BaseModel):
    mode: str
    on: Optional[bool] = None

def read_sensors():
    # Valores demostrativos simulados; no proceden de sensores físicos.
    return {
        "temperature": round(random.uniform(19.0, 29.0), 1),
        "air_humidity": round(random.uniform(40.0, 75.0), 1),
        "soil_humidity": round(random.uniform(18.0, 65.0), 1)
    }

def state_for(sensors):
    with db() as con:
        settings = con.execute("SELECT mode,manual_on FROM settings WHERE id=1").fetchone()
        mode, manual_on = settings["mode"], bool(settings["manual_on"])
        pump_on = sensors["soil_humidity"] < 30.0 if mode == "AUTO" else manual_on
        con.execute("""INSERT INTO events(temperature,air_humidity,soil_humidity,pump_on,mode,event_type,created_at)
                       VALUES(?,?,?,?,?,?,?)""",
                    (sensors["temperature"], sensors["air_humidity"], sensors["soil_humidity"],
                     int(pump_on), mode, "LECTURA", now()))
    return {**sensors, "pump_on": pump_on, "pump_status": "REGANDO" if pump_on else "STANDBY",
            "mode": mode, "threshold": 30.0, "simulated": True}

@app.get("/health")
def health():
    return {"status": "ok", "service": "Invernadero IoT API"}

@app.post("/auth/register")
def register(data: Credentials):
    salt = secrets.token_bytes(16)
    digest = password_digest(data.password, salt)
    try:
        with db() as con:
            con.execute("INSERT INTO users(username,salt,password_hash,created_at) VALUES(?,?,?,?)",
                        (data.username, b64(salt), b64(digest), now()))
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="El usuario ya existe")
    return {"message": "Usuario creado"}

@app.post("/auth/login")
def login(data: Credentials):
    with db() as con:
        user = con.execute("SELECT * FROM users WHERE username=?", (data.username,)).fetchone()
    if not user:
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    salt = base64.urlsafe_b64decode(user["salt"] + "=" * (-len(user["salt"]) % 4))
    expected = base64.urlsafe_b64decode(user["password_hash"] + "=" * (-len(user["password_hash"]) % 4))
    if not hmac.compare_digest(password_digest(data.password, salt), expected):
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    return {"access_token": make_token(data.username), "token_type": "bearer"}

@app.get("/api/state")
def get_state(authorization: Optional[str] = Header(default=None)):
    current_user(authorization)
    return state_for(read_sensors())

@app.post("/api/irrigation")
def set_irrigation(command: IrrigationCommand, authorization: Optional[str] = Header(default=None)):
    username = current_user(authorization)
    mode = command.mode.upper()
    if mode not in ("AUTO", "MANUAL"):
        raise HTTPException(status_code=400, detail="Modo debe ser AUTO o MANUAL")
    if mode == "MANUAL" and command.on is None:
        raise HTTPException(status_code=400, detail="En modo MANUAL indique on: true/false")
    with db() as con:
        manual_on = int(bool(command.on)) if mode == "MANUAL" else 0
        con.execute("UPDATE settings SET mode=?,manual_on=? WHERE id=1", (mode, manual_on))
        con.execute("""INSERT INTO events(temperature,air_humidity,soil_humidity,pump_on,mode,event_type,created_at)
                       VALUES(?,?,?,?,?,?,?)""",
                    (0, 0, 0, manual_on, mode, "CAMBIO_RIEGO:" + username, now()))
    return {"message": "Configuración actualizada", "mode": mode, "manual_on": bool(manual_on)}

@app.get("/api/history")
def history(limit: int = 30, authorization: Optional[str] = Header(default=None)):
    current_user(authorization)
    limit = max(1, min(limit, 100))
    with db() as con:
        rows = con.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(row) for row in rows]
