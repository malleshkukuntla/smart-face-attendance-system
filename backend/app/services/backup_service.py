import re
import shutil
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from flask import current_app

from ..extensions import db
from ..utils.helpers import ApiError

NAME_RE = re.compile(r"^attendance_backup_\d{8}_\d{6}\.db$")


def _db_path():
    url = db.engine.url
    if url.get_backend_name() != "sqlite" or not url.database or url.database == ":memory:":
        raise ApiError("Backup/restore is supported for file-based SQLite databases only", 400)
    return Path(url.database)


def _dir():
    p = Path(current_app.config["BACKUP_DIR"]); p.mkdir(parents=True, exist_ok=True); return p


def validate(path):
    """Open the file read-only, run integrity_check and make sure core tables exist."""
    try:
        con = sqlite3.connect(f"file:{Path(path).as_posix()}?mode=ro", uri=True)
        try:
            if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                return False, "integrity check failed"
            tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        finally:
            con.close()
    except sqlite3.Error as e:
        return False, f"not a valid SQLite file ({e.__class__.__name__})"
    missing = {"users", "attendance", "audit_logs"} - tables
    return (False, f"missing tables: {sorted(missing)}") if missing else (True, "ok")


def create():
    src = _db_path()

    timestamp = datetime.now()
    while True:
        dest = _dir() / f"attendance_backup_{timestamp:%Y%m%d_%H%M%S}.db"
        if not dest.exists():
            break
        timestamp += timedelta(seconds=1)

    s, d = sqlite3.connect(src), sqlite3.connect(dest)
    try:
        s.backup(d)
    finally:
        d.close()
        s.close()

    good, msg = validate(dest)
    if not good:
        dest.unlink(missing_ok=True)
        raise ApiError(f"Backup failed validation: {msg}", 500)

    return dest.name


def list_backups():
    return [{"filename": p.name, "size_kb": round(p.stat().st_size / 1024, 1),
             "created": datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds")}
            for p in sorted(_dir().glob("attendance_backup_*.db"), reverse=True)]


def resolve(filename):
    if not NAME_RE.match(filename or ""):
        raise ApiError("Invalid backup filename", 422)
    p = _dir() / filename
    if not p.exists():
        raise ApiError("Backup not found", 404)
    return p


def restore(filename):
    p = resolve(filename)
    good, msg = validate(p)
    if not good:
        raise ApiError(f"Backup is not valid: {msg}", 422)

    target = _db_path()
    safety = create()  # always keep a copy of the current state first

    db.session.remove()
    db.engine.dispose()

    Path(str(target) + "-wal").unlink(missing_ok=True)
    Path(str(target) + "-shm").unlink(missing_ok=True)

    shutil.copyfile(p, target)
    return safety