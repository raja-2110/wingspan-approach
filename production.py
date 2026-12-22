"""Production entry point, one SQLite writer and one rate limiter process."""
import os
from pathlib import Path
if len(os.getenv("SESSION_SECRET","")) < 32 or os.getenv("LOCAL_HTTP") == "1":
    raise RuntimeError("Set a random SESSION_SECRET (32+ characters) and require HTTPS")
from server import app, db
path = Path(app.config["DATABASE"]).resolve()
if path.is_relative_to(Path(__file__).resolve().parent):
    raise RuntimeError("Place the database outside the application directory")
with app.app_context():
    db().execute("PRAGMA journal_mode=WAL")
    db().execute("SELECT name FROM accounts LIMIT 1")
