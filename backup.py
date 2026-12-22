"""Create a consistent SQLite snapshot, including committed WAL entries."""
from pathlib import Path
import os
import sqlite3
import sys

def backup(source, destination):
    if not source.is_file():
        raise FileNotFoundError(source)
    os.close(os.open(destination,os.O_CREAT | os.O_WRONLY | os.O_EXCL,0o600))
    with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as src, sqlite3.connect(destination) as dst:
        src.backup(dst)
        if dst.execute("PRAGMA integrity_check").fetchone()!=("ok",):
            raise RuntimeError("Snapshot integrity check failed")

if __name__ == "__main__":
    backup(Path(os.environ["WING_DB"]).resolve(),Path(sys.argv[1]))
