"""Single-instance Wingspan logbook server. Static practice pages also run offline."""
import json
import time
import urllib.request
import os
import re
import secrets
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from flask import Flask, abort, g, request, send_from_directory, session
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.security import generate_password_hash, check_password_hash

ROOT = Path(__file__).resolve().parent
app = Flask(__name__, static_folder=None)
app.config.update(
    SECRET_KEY=os.environ.get("SESSION_SECRET") or secrets.token_hex(32),
    SESSION_COOKIE_SECURE=os.environ.get("LOCAL_HTTP") != "1",
    SESSION_COOKIE_SAMESITE="Strict", SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_NAME="wing_account", PERMANENT_SESSION_LIFETIME=timedelta(hours=4),
    MAX_CONTENT_LENGTH=8192,
    DATABASE=os.environ.get("WING_DB", str(ROOT.parent / "wing-private.sqlite3")),
)
limiter = Limiter(get_remote_address, app=app, storage_uri="memory://")
dummy = generate_password_hash(secrets.token_urlsafe())

def db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.executescript("""
        CREATE TABLE IF NOT EXISTS accounts(name TEXT PRIMARY KEY, password TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, owner TEXT, expires INTEGER);
        CREATE TABLE IF NOT EXISTS recovery(owner TEXT PRIMARY KEY, code TEXT);
        CREATE TABLE IF NOT EXISTS flights(id INTEGER PRIMARY KEY AUTOINCREMENT, owner TEXT NOT NULL, data TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS owner_index ON flights(owner);
        """)
    return g.db

@app.teardown_appcontext
def close_db(error):
    conn = g.pop("db", None)
    if conn:
        conn.close()

@app.after_request
def headers(response):
    response.headers.update({"Cache-Control":"no-store","X-Content-Type-Options":"nosniff",
                             "X-Frame-Options":"DENY","Referrer-Policy":"no-referrer"})
    if request.path == "/account.html":
        response.headers["Content-Security-Policy"] = "default-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'"
    return response

@app.get("/")
@app.get("/<path:file>")
def page(file="index.html"):
    if not re.fullmatch(r"(?:careers/)?[\w-]+\.html|(?:practice|flight)\.css|(?:practice-pdf|account|questions-bank|mock-test-app|trends|study)\.js",file):
        abort(404)
    return send_from_directory(ROOT,file)

@app.post("/api/<action>")
@limiter.limit("12 per minute", exempt_when=lambda: request.path not in ("/api/login","/api/register","/api/reset","/api/code","/api/explain"))
def api(action):
    # Only our same-origin JS sends this non-simple header. No CORS enabled.
    if request.headers.get("X-Wingspan") != "1" or not request.is_json:
        abort(403)
    data = request.get_json()
    if not isinstance(data,dict):
        abort(400)
    token = session.get("token")
    if action == "features":
        return {"tutor":bool(os.getenv("OPENAI_API_KEY"))}
    if action == "logout":
        with db() as conn:
            conn.execute("DELETE FROM sessions WHERE token=?", (token,))
        session.clear()
        return {}
    if action in ("login","register","reset"):
        name, password = data.get("name"), data.get("password")
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_-]{3,32}",name) or not isinstance(password,str) or not 12<=len(password)<=128:
            abort(400)
        name = name.lower()
        if action == "reset":
            code = data.get("code")
            if not isinstance(code,str) or not 1<=len(code)<=100:
                abort(400)
            row = db().execute("SELECT code FROM recovery WHERE owner=?", (name,)).fetchone()
            if not check_password_hash(row[0] if row else dummy,code) or not row:
                abort(401)
            with db() as conn:
                if not conn.execute("DELETE FROM recovery WHERE owner=? AND code=?", (name,row[0])).rowcount:
                    abort(401)
                conn.execute("UPDATE accounts SET password=? WHERE name=?", (generate_password_hash(password),name))
                conn.execute("DELETE FROM sessions WHERE owner=?", (name,))
            session.clear()
            return {}
        if action == "register":
            try:
                with db() as conn:
                    conn.execute("INSERT INTO accounts VALUES (?,?)",(name,generate_password_hash(password)))
            except sqlite3.IntegrityError:
                abort(409)
        else:
            row = db().execute("SELECT password FROM accounts WHERE name=?",(name,)).fetchone()
            if not check_password_hash(row[0] if row else dummy,password) or not row:
                abort(401)
        session.clear()
        session.permanent = True
        token = session["token"] = secrets.token_urlsafe(32)
        with db() as conn:
            conn.execute("DELETE FROM sessions WHERE expires<=?", (time.time(),))
            if action == "login" and not conn.execute("SELECT 1 FROM accounts WHERE name=? AND password=?", (name,row[0])).fetchone():
                abort(401)
            conn.execute("INSERT INTO sessions VALUES(?,?,?)", (token,name,time.time()+14400))
    current = db().execute("SELECT owner FROM sessions WHERE token=? AND expires>?", (token,time.time())).fetchone()
    if not current:
        abort(401)
    owner = current[0]
    if action == "explain":
        key=os.getenv("OPENAI_API_KEY")
        if not key:
            abort(503)
        bank=json.loads((ROOT/"study-bank.json").read_text())
        index=data.get("id")
        if type(index) is not int or not 1<=index<=len(bank):
            abort(400)
        payload={"model":os.getenv("TUTOR_MODEL","gpt-4.1-mini"),"store":False,
                 "max_output_tokens":250,
                 "instructions":"Explain this practice answer in 2 short sentences using only the supplied notes. Never give operational directions or invent regulations. If evidence is insufficient, say so.",
                 "input":json.dumps(bank[index-1])}
        req=urllib.request.Request("https://api.openai.com/v1/responses",data=json.dumps(payload).encode(),
                                  headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(req,timeout=15) as res:
                result=json.load(res)
            if result.get("status")!="completed":
                abort(502)
            return {"text":next(part["text"] for item in result["output"] for part in item.get("content",[]) if part.get("type")=="output_text")}
        except (OSError,ValueError,KeyError,StopIteration):
            abort(502)
    if action == "code":
        password = data.get("password")
        if not isinstance(password,str) or len(password)>128:
            abort(400)
        stored = db().execute("SELECT password FROM accounts WHERE name=?", (owner,)).fetchone()[0]
        if not check_password_hash(stored,password):
            abort(400)
        code = secrets.token_urlsafe(24)
        with db() as conn:
            if not conn.execute("INSERT OR REPLACE INTO recovery SELECT name,? FROM accounts WHERE name=? AND password=?", (generate_password_hash(code),owner,stored)).rowcount:
                abort(401)
        return {"code":code}
    if action in ("save","delete"):
        if data.pop("account",None) != owner:
            abort(403)
        with db() as conn:
            if action == "save":
                fields = {"date","aircraft","route","hours","pilot","registration"}
                if set(data)!=fields or any(not isinstance(v,str) or not 1<=len(v.strip())<=100 for v in data.values()):
                    abort(400)
                try:
                    date.fromisoformat(data["date"])
                except ValueError:
                    abort(400)
                if not re.fullmatch(r"[0-9]{1,2}(?:\.[0-9])?",data["hours"]) or not 0<float(data["hours"])<=24:
                    abort(400)
                conn.execute("INSERT INTO flights(owner,data) VALUES (?,?)",(owner,json.dumps(data)))
            elif type(data.get("id")) is not int or not 0<data["id"]<2**63 or not conn.execute(
                "DELETE FROM flights WHERE id=? AND owner=?",(data["id"],owner)).rowcount:
                abort(404)
    elif action not in ("login","register","list"):
        abort(404)
    rows = db().execute("SELECT id,data FROM flights WHERE owner=? ORDER BY id DESC",(owner,))
    return {"user":owner,"flights":[dict(json.loads(payload),id=i) for i,payload in rows]}

if __name__ == "__main__":
    app.run(port=5050)
