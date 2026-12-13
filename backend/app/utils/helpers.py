import json
import re
from collections import defaultdict, deque
from datetime import date, time
from functools import wraps
from time import monotonic

from flask import current_app, g, jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from ..extensions import db
from ..models import AuditLog, Notification, SystemSettings, User


class ApiError(Exception):
    def __init__(self, message, status=400, errors=None):
        super().__init__(message)
        self.message, self.status, self.errors = message, status, errors


def ok(data=None, message=None, status=200, **extra):
    out = {"success": True}
    if message:
        out["message"] = message
    if data is not None:
        out["data"] = data
    out.update(extra)
    return jsonify(out), status


def fail(message, status=400, errors=None):
    out = {"success": False, "message": message}
    if errors:
        out["errors"] = errors
    return jsonify(out), status


def body():
    d = request.get_json(silent=True)
    return d if isinstance(d, dict) else {}


def require(d, *fields):
    missing = {f: "This field is required" for f in fields if d.get(f) in (None, "", [])}
    if missing:
        raise ApiError("Validation failed", 422, missing)


EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^\+?\d{10,15}$")


def validate_password(pw):
    errs = []
    if not isinstance(pw, str) or len(pw) < 8:
        errs.append("at least 8 characters")
    else:
        if not re.search(r"[A-Z]", pw): errs.append("an uppercase letter")
        if not re.search(r"[a-z]", pw): errs.append("a lowercase letter")
        if not re.search(r"\d", pw): errs.append("a digit")
        if not re.search(r"[^A-Za-z0-9]", pw): errs.append("a special character")
    return ("Password needs " + ", ".join(errs)) if errs else None


def to_int(v, field="value"):
    try:
        return int(v)
    except (TypeError, ValueError):
        raise ApiError("Validation failed", 422, {field: "Must be a number"})


def to_date(v, field="date"):
    try:
        return date.fromisoformat(str(v))
    except ValueError:
        raise ApiError("Validation failed", 422, {field: "Use YYYY-MM-DD"})


def to_time(v, field="time"):
    try:
        return time.fromisoformat(str(v))
    except ValueError:
        raise ApiError("Validation failed", 422, {field: "Use HH:MM"})


def get_or_404(model, pk, label=None):
    obj = db.session.get(model, pk) if pk is not None else None
    if obj is None:
        raise ApiError(f"{label or model.__name__} not found", 404)
    return obj


def paginate(query, serializer, max_per=100):
    page = max(to_int(request.args.get("page", 1), "page"), 1)
    per = min(max(to_int(request.args.get("per_page", 20), "per_page"), 1), max_per)
    total = query.count()
    items = query.limit(per).offset((page - 1) * per).all()
    return {"items": [serializer(i) for i in items], "page": page, "per_page": per,
            "total": total, "pages": max((total + per - 1) // per, 1)}


def sort_clause(allowed, default):
    key = request.args.get("sort_by", default)
    col = allowed.get(key) or allowed[default]
    return col.desc() if request.args.get("order", "desc").lower() == "desc" else col.asc()


# ---------- auth ----------
def roles_required(*roles):
    def deco(fn):
        @wraps(fn)
        def wrapper(*a, **k):
            verify_jwt_in_request()
            user = db.session.get(User, int(get_jwt_identity()))
            if not user or not user.is_active:
                raise ApiError("Account not found or deactivated", 401)
            if roles and user.role not in roles:
                raise ApiError("You do not have permission to do this", 403)
            g.user = user
            return fn(*a, **k)
        return wrapper
    return deco


_hits = defaultdict(deque)


def rate_limit(limit, window=60):
    def deco(fn):
        @wraps(fn)
        def wrapper(*a, **k):
            if current_app.config.get("RATE_LIMIT_ENABLED", True):
                key = (fn.__name__, request.remote_addr)
                q, now = _hits[key], monotonic()
                while q and now - q[0] > window:
                    q.popleft()
                if len(q) >= limit:
                    raise ApiError("Too many requests. Please wait and try again.", 429)
                q.append(now)
            return fn(*a, **k)
        return wrapper
    return deco


# ---------- audit / notify / settings ----------
def audit(action, entity=None, entity_id=None, details=None, actor=None):
    actor = actor or getattr(g, "user", None)
    db.session.add(AuditLog(actor_id=actor.id if actor else None, action=action, entity=entity,
                            entity_id=str(entity_id) if entity_id is not None else None,
                            details=json.dumps(details, default=str) if details else None,
                            ip_address=request.remote_addr if request else None))


def notify(user_id, title, message, kind="info"):
    db.session.add(Notification(user_id=user_id, title=title[:150], message=message[:500], kind=kind))


DEFAULT_SETTINGS = {
    "min_attendance_percent": "75",
    "recognition_threshold": "0.45",       # cosine similarity needed to accept a match
    "recognition_margin": "0.05",          # best match must beat runner-up by this margin
    "duplicate_face_threshold": "0.60",    # block enrolling a face too similar to another student
    "liveness_min_yaw_range": "0.35",      # required head-turn swing (nose offset / eye distance)
    "face_retention_days": "365",
    "leave_policy": "excuse",              # excuse = approved leave days excluded from percentage; none = ignored
    "min_face_samples": "5",
}


def get_setting(key):
    row = SystemSettings.query.filter_by(key=key).first()
    return row.value if row else DEFAULT_SETTINGS[key]


def get_float(key):
    return float(get_setting(key))


def get_int(key):
    return int(float(get_setting(key)))
